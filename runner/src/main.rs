mod github;

use std::{
    env,
    fs::{File, OpenOptions},
    io::Write,
    os::unix::fs::{OpenOptionsExt, PermissionsExt},
    path::{Path, PathBuf},
    process::Stdio,
};

use anyhow::{Context, Result, ensure};
use clap::Parser;
use github::GitHub;
use tokio::{
    process::Command,
    signal::unix::{SignalKind, signal},
};

/// Run trusted GitHub Actions benchmarks on one dedicated Apple Silicon Mac.
#[derive(Parser)]
#[command(version)]
enum Cli {
    /// Verify the GitHub group without creating a runner.
    Check { group_id: u64 },
    /// Serve one benchmark at a time using an unpacked actions/runner release.
    Agent {
        group_id: u64,
        runner_dir: PathBuf,
        /// Stop after the first listener exits.
        #[arg(long)]
        once: bool,
    },
}

fn reserve_host(path: &Path) -> Result<File> {
    // Keep one inode across service restarts, accounts and working directories.
    let lock = OpenOptions::new()
        .read(true)
        .write(true)
        .create(true)
        .truncate(false)
        .mode(0o600)
        .custom_flags(libc::O_NOFOLLOW)
        .open(path)?;
    lock.try_lock()
        .context("a benchmark agent already owns this host")?;
    Ok(lock)
}

fn job_hook() -> Result<tempfile::TempPath> {
    // The group controls routing. Recheck the actual job before any workflow step.
    let mut hook = tempfile::Builder::new().suffix(".sh").tempfile()?;
    writeln!(
        hook,
        r#"#!/bin/sh
set -eu
test "$GITHUB_WORKFLOW_REF" = '{}'
test "$GITHUB_EVENT_NAME" = workflow_dispatch
test "$GITHUB_REF" = refs/heads/main
test "$GITHUB_JOB" = panel"#,
        github::WORKFLOW
    )?;
    hook.as_file()
        .set_permissions(std::fs::Permissions::from_mode(0o700))?;
    Ok(hook.into_temp_path())
}

async fn serve(github: GitHub<'_>, root: &Path, once: bool) -> Result<()> {
    let root = root.canonicalize().context("locating actions/runner")?;
    let listener = root.join("bin/Runner.Listener");
    let meta = listener
        .metadata()
        .context("missing actions/runner executable")?;
    ensure!(
        meta.is_file() && meta.permissions().mode() & 0o111 != 0,
        "invalid Runner.Listener"
    );
    let mut stop = signal(SignalKind::terminate())?;
    let mut interrupt = signal(SignalKind::interrupt())?;
    let hook = job_hook()?;

    loop {
        // Never overwrite an existing registration, including an interrupted JIT session.
        for file in [".runner", ".credentials", ".credentials_rsaparams", ".env"] {
            ensure!(
                !root.join(file).try_exists()?,
                "expected a clean runner directory, found {file}"
            );
        }
        let config = github.register().await?;
        let mut command = Command::new(&listener);
        command
            .current_dir(&root)
            .arg("run")
            .env_clear()
            .stdin(Stdio::null())
            .kill_on_drop(true);
        for key in [
            "HOME",
            "USER",
            "LOGNAME",
            "PATH",
            "LANG",
            "TMPDIR",
            "DEVELOPER_DIR",
        ] {
            if let Some(value) = env::var_os(key) {
                command.env(key, value);
            }
        }
        let mut child = command
            .env("ACTIONS_RUNNER_HOOK_JOB_STARTED", &hook)
            .env("ACTIONS_RUNNER_INPUT_JITCONFIG", config)
            .spawn()?;
        drop(command);
        let status = tokio::select! {
            status = child.wait() => Some(status?),
            _ = stop.recv() => None,
            _ = interrupt.recv() => None,
        };
        let Some(status) = status else {
            // Let the official listener cancel its worker before releasing the host.
            if let Some(pid) = child.id() {
                Command::new("/bin/kill")
                    .args(["-INT", &pid.to_string()])
                    .status()
                    .await?;
            }
            child.wait().await?;
            return Ok(());
        };
        ensure!(status.success(), "Runner.Listener exited with {status}");
        if once {
            return Ok(());
        }
    }
}

#[tokio::main(flavor = "current_thread")]
async fn main() -> Result<()> {
    let gh = Path::new("gh");
    match Cli::parse() {
        Cli::Check { group_id } => {
            GitHub { gh, group_id }.check().await?;
            println!("Group {group_id} is restricted to the benchmark workflow.");
            Ok(())
        }
        Cli::Agent {
            group_id,
            runner_dir,
            once,
        } => {
            ensure!(
                cfg!(all(target_os = "macos", target_arch = "aarch64")),
                "this benchmark requires Apple Silicon macOS"
            );
            let _lease = reserve_host(Path::new("/tmp/zendev-benchmark.lock"))?;
            serve(GitHub { gh, group_id }, &runner_dir, once).await
        }
    }
}

#[cfg(test)]
mod tests;

use std::path::Path;

use anyhow::{Context, Result, ensure};
use serde::{Deserialize, de::DeserializeOwned};
use tokio::{
    process::Command,
    time::{Duration, timeout},
};

const GROUP: &str = "zendev-benchmark";
pub const WORKFLOW: &str = "zendev-lab/zendev/.github/workflows/ce-benchmark.yml@refs/heads/main";
const LABEL: &str = "zendev-benchmark-macos-arm64";

#[derive(Deserialize)]
struct Group {
    name: String,
    visibility: String,
    restricted_to_workflows: bool,
    selected_workflows: Vec<String>,
    allows_public_repositories: bool,
}

#[derive(Deserialize)]
struct Access {
    total_count: u64,
    repositories: Vec<Repository>,
}

#[derive(Deserialize)]
struct Repository {
    full_name: String,
}

#[derive(Deserialize)]
struct Registration {
    encoded_jit_config: String,
}

pub struct GitHub<'a> {
    pub gh: &'a Path,
    pub group_id: u64,
}

impl GitHub<'_> {
    async fn api<T: DeserializeOwned>(&self, args: &[&str]) -> Result<T> {
        let output = timeout(
            Duration::from_secs(30),
            Command::new(self.gh)
                .args(["api", "--hostname", "github.com"])
                .args(args)
                .env("GH_PROMPT_DISABLED", "1")
                .kill_on_drop(true)
                .output(),
        )
        .await
        .context("GitHub API timed out")??;
        // Neither a failed response nor a malformed registration belongs in the agent log.
        ensure!(
            output.status.success(),
            "gh api {} failed ({})",
            args[0],
            output.status
        );
        serde_json::from_slice(&output.stdout)
            .map_err(|_| anyhow::anyhow!("invalid GitHub API response"))
    }

    pub async fn check(&self) -> Result<()> {
        let path = format!("orgs/zendev-lab/actions/runner-groups/{}", self.group_id);
        let group: Group = self.api(&[&path]).await?;
        ensure!(
            group.name == GROUP
                && group.visibility == "selected"
                && group.restricted_to_workflows
                && group.selected_workflows == [WORKFLOW]
                && group.allows_public_repositories,
            "refusing group {}: require {GROUP} restricted to {WORKFLOW} with access to the public repository",
            self.group_id
        );
        let access: Access = self.api(&[&format!("{path}/repositories")]).await?;
        ensure!(
            access.total_count == 1
                && matches!(&access.repositories[..], [repo] if repo.full_name == "zendev-lab/zendev"),
            "grant the benchmark group access to zendev-lab/zendev only"
        );
        Ok(())
    }

    pub async fn register(&self) -> Result<String> {
        self.check().await?;
        let registration: Registration = self
            .api(&[
                "orgs/zendev-lab/actions/runners/generate-jitconfig",
                "--method",
                "POST",
                "-f",
                "name=zendev-benchmark-mac",
                "-F",
                &format!("runner_group_id={}", self.group_id),
                "-f",
                &format!("labels[]={LABEL}"),
            ])
            .await?;
        ensure!(
            !registration.encoded_jit_config.is_empty(),
            "empty JIT configuration"
        );
        Ok(registration.encoded_jit_config)
    }
}

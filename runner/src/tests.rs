use super::*;
use serde_json::json;
use std::fs;
use tempfile::{TempDir, tempdir};

fn script(path: &Path, body: &str) {
    fs::write(path, format!("#!/bin/sh\nset -eu\n{body}\n")).unwrap();
    fs::set_permissions(path, fs::Permissions::from_mode(0o700)).unwrap();
}

struct Fixture(TempDir);

impl Fixture {
    fn new() -> Self {
        let fixture = Self(tempdir().unwrap());
        let root = fixture.0.path();
        fs::create_dir(root.join("bin")).unwrap();
        fs::write(root.join("group"), json!({
            "name": "zendev-benchmark",
            "visibility": "selected",
            "restricted_to_workflows": true,
            "selected_workflows": ["zendev-lab/zendev/.github/workflows/ce-benchmark.yml@refs/heads/main"],
            "allows_public_repositories": true,
        }).to_string()).unwrap();
        fs::write(
            root.join("access"),
            r#"{"total_count":1,"repositories":[{"full_name":"zendev-lab/zendev"}]}"#,
        )
        .unwrap();
        script(
            &root.join("gh"),
            r#"
            cd "$(dirname "$0")"
            case "$4" in
                orgs/zendev-lab/actions/runner-groups/7) cat group ;;
                orgs/zendev-lab/actions/runner-groups/7/repositories) cat access ;;
                orgs/zendev-lab/actions/runners/generate-jitconfig)
                    echo "$*" >> registrations
                    echo '{"encoded_jit_config":"one-job"}' ;;
                *) exit 2 ;;
            esac
        "#,
        );
        fixture.listener(
            r#"
            test "$#" = 1 && test "$1" = run || exit 3
            test "$ACTIONS_RUNNER_INPUT_JITCONFIG" = one-job
            echo job >> jobs
        "#,
        );
        fixture
    }

    fn listener(&self, body: &str) {
        script(&self.0.path().join("bin/Runner.Listener"), body);
    }

    async fn run(&self, once: bool) -> Result<()> {
        let root = self.0.path();
        let gh = root.join("gh");
        let github = GitHub {
            gh: &gh,
            group_id: 7,
        };
        serve(github, root, once).await
    }
}

#[tokio::test]
async fn one_registration_serves_one_benchmark() {
    let fixture = Fixture::new();
    fixture.run(true).await.unwrap();
    let root = fixture.0.path();
    assert_eq!(fs::read_to_string(root.join("jobs")).unwrap(), "job\n");
    let requests = fs::read_to_string(root.join("registrations")).unwrap();
    assert_eq!(requests.lines().count(), 1);
    assert!(requests.contains("runner_group_id=7"));
    assert!(requests.contains("labels[]=zendev-benchmark-macos-arm64"));
}

#[tokio::test]
async fn rechecks_access_between_jobs_and_stops_if_it_changes() {
    let fixture = Fixture::new();
    fixture.listener(
        r#"
        echo job >> jobs
        if [ "$(wc -l < jobs)" -eq 2 ]; then
            echo '{"total_count":2,"repositories":[]}' > access
        fi
    "#,
    );
    let err = tokio::time::timeout(std::time::Duration::from_secs(5), fixture.run(false))
        .await
        .unwrap()
        .unwrap_err();
    assert!(err.to_string().contains("access"));
    let root = fixture.0.path();
    assert_eq!(fs::read_to_string(root.join("jobs")).unwrap(), "job\njob\n");
    assert_eq!(
        fs::read_to_string(root.join("registrations"))
            .unwrap()
            .lines()
            .count(),
        2
    );
}

#[tokio::test]
async fn refuses_unrestricted_or_unreviewed_workflows_before_registration() {
    let fixture = Fixture::new();
    let root = fixture.0.path();
    let path = root.join("group");
    let original = fs::read_to_string(&path).unwrap();
    for input in [
        original.replace(
            "\"restricted_to_workflows\":true",
            "\"restricted_to_workflows\":false",
        ),
        original.replace("refs/heads/main", "refs/heads/topic"),
        original.replace("ce-benchmark.yml", "ci-tests.yml"),
        original.replace("\"selected\"", "\"all\""),
    ] {
        fs::write(&path, input).unwrap();
        assert!(
            fixture
                .run(true)
                .await
                .unwrap_err()
                .to_string()
                .contains("refusing group")
        );
    }
    assert!(!root.join("registrations").exists());
}

#[tokio::test]
async fn never_replaces_an_existing_listener_or_retries_a_failed_one() {
    let fixture = Fixture::new();
    let root = fixture.0.path();
    fixture.listener("exit 17");
    assert!(
        fixture
            .run(false)
            .await
            .unwrap_err()
            .to_string()
            .contains("17")
    );
    fs::write(root.join(".runner"), "existing").unwrap();
    assert!(fixture.run(true).await.is_err());
    assert_eq!(
        fs::read_to_string(root.join(".runner")).unwrap(),
        "existing"
    );
    assert_eq!(
        fs::read_to_string(root.join("registrations"))
            .unwrap()
            .lines()
            .count(),
        1
    );
}

#[test]
fn host_reservation_lasts_until_release() {
    let root = tempdir().unwrap();
    let path = root.path().join("lock");
    let lease = reserve_host(&path).unwrap();
    assert!(reserve_host(&path).is_err());
    drop(lease);
    reserve_host(&path).unwrap();
}

#[test]
fn job_hook_accepts_only_the_manual_main_panel_job() {
    let hook = job_hook().unwrap();
    for (name, value, accepted) in [
        ("GITHUB_JOB", "panel", true),
        ("GITHUB_JOB", "build", false),
        ("GITHUB_WORKFLOW_REF", "another-workflow", false),
        ("GITHUB_EVENT_NAME", "pull_request", false),
        ("GITHUB_REF", "refs/heads/topic", false),
    ] {
        let result = std::process::Command::new("/bin/sh")
            .arg(&hook)
            .env_clear()
            .env("GITHUB_WORKFLOW_REF", github::WORKFLOW)
            .env("GITHUB_JOB", "panel")
            .env("GITHUB_EVENT_NAME", "workflow_dispatch")
            .env("GITHUB_REF", "refs/heads/main")
            .env(name, value)
            .status()
            .unwrap();
        assert_eq!(result.success(), accepted, "{name}={value}");
    }
}

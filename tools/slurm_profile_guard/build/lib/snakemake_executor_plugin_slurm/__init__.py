"""Stand-in so a Slurm profile names an executor outside the cluster environment.

The real plugin is installed only in the cluster Pixi environment. This module
registers the name ``slurm`` and then refuses to run a job. The settings below
only exist so the profile's flags parse. They do not submit anything.
"""

from dataclasses import dataclass, field

from snakemake_interface_executor_plugins.executors.base import AbstractExecutor
from snakemake_interface_executor_plugins.settings import (
    CommonSettings,
    ExecutorSettingsBase,
)

MESSAGE = (
    "Slurm profiles need the cluster Pixi environment "
    "(snakemake-executor-plugin-slurm>=2.8). "
    "The default environment does not provide that plugin. "
    "Run: pixi run -e cluster -- snakemake --profile profiles/elja"
)

@dataclass
class ExecutorSettings(ExecutorSettingsBase):
    no_requeue: bool = field(default=False, metadata={"help": "Accepted and ignored."})
    init_seconds_before_status: int = field(
        default=0, metadata={"help": "Accepted and ignored."}
    )
    jobname_prefix: str = field(default="", metadata={"help": "Accepted and ignored."})
    logdir: str = field(default="", metadata={"help": "Accepted and ignored."})
    keep_successful_logs: bool = field(
        default=False, metadata={"help": "Accepted and ignored."}
    )


common_settings = CommonSettings(
    non_local_exec=True,
    implies_no_shared_fs=False,
    job_deploy_sources=False,
    pass_envvar_declarations_to_cmd=False,
    auto_deploy_default_storage_provider=False,
)


class Executor(AbstractExecutor):
    def __init__(self, *args, **kwargs):
        raise SystemExit(MESSAGE)

    def run_job(self, job):
        raise SystemExit(MESSAGE)

    def shutdown(self):
        raise SystemExit(MESSAGE)

    def cancel(self):
        raise SystemExit(MESSAGE)

    def handle_job_success(self, job):
        raise SystemExit(MESSAGE)

    def handle_job_error(self, job):
        raise SystemExit(MESSAGE)

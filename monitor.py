"""
Copyright (c) AtLongLast Analytics LLC

Licensed under the Apache License, Version 2.0

Project: https://github.com/AtLongLastAnalytics/vigil
Author: Robert Long
Date: 2026-03
Version: 0.1.0

File: monitor.py
Description: Fetches recent pipeline run data from an Azure Synapse workspace using
    the Artifacts client.
"""

# import standard library
import logging
from datetime import datetime, timedelta, timezone

# import third-party libraries
from azure.identity import DefaultAzureCredential
from azure.synapse.artifacts import ArtifactsClient
from tenacity import before_sleep_log, retry, stop_after_attempt, wait_exponential

# import project modules
from config import Config
from constants import PipelineStatus

# initialize logger
logger = logging.getLogger(__name__)


def get_credential(config: Config) -> DefaultAzureCredential:
    """
    Create and return Azure credential for authentication.

    Uses managed identity if configured, otherwise uses DefaultAzureCredential
    which supports az login, environment variables, or other auth methods.

    Args:
        config (Config): configuration object specifying the managed identity client ID

    Returns:
        DefaultAzureCredential: Azure credential for authenticating with Azure services
    """
    if config.managed_identity_client_id:
        logger.debug(
            f"Using managed identity: {config.managed_identity_client_id}"
        )
        return DefaultAzureCredential(
            managed_identity_client_id=config.managed_identity_client_id
        )
    else:
        logger.debug("Using DefaultAzureCredential (az login or environment)")
        return DefaultAzureCredential()


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=30),
    before_sleep=before_sleep_log(logger, logging.WARNING),
    reraise=True,
)
def get_recent_pipeline_runs(credential: DefaultAzureCredential, config: Config) -> list[dict]:
    """
    Fetch recent pipeline runs from Synapse workspace.

    Retries up to 3 times with exponential backoff on transient failures.

    Args:
        credential (DefaultAzureCredential): Azure credential for authentication
        config (Config): configuration object with Synapse endpoint and hours_back settings

    Returns:
        list[dict]: list of dictionaries containing pipeline run information

    Raises:
        Exception: if all retry attempts fail
    """
    now = datetime.now(timezone.utc)
    start_time = now - timedelta(hours=config.hours_back)

    logger.info(f"Fetching pipeline runs from {start_time} to {now} (UTC)")

    artifacts_client = ArtifactsClient(credential, config.synapse_endpoint)
    pipeline_runs = []
    continuation_token = None

    while True:
        filter_params = {
            "lastUpdatedAfter": start_time,
            "lastUpdatedBefore": now
        }

        if continuation_token:
            filter_params["continuationToken"] = continuation_token

        logger.debug(f"Querying pipeline runs with filter params: {filter_params}")

        result = artifacts_client.pipeline_run.query_pipeline_runs_by_workspace(
            filter_parameters=filter_params
        )

        has_continuation = bool(continuation_token)
        logger.info(
            f"Retrieved {len(result.value)} pipeline runs "
            f"(continuation: {has_continuation})"
        )

        for run in result.value:
            trigger_name = "Manual"
            trigger_type = "Manual"

            if hasattr(run, "invoked_by") and run.invoked_by:
                trigger_name = getattr(run.invoked_by, "name", "Manual")
                trigger_type = getattr(run.invoked_by, "invoked_by_type", "Manual")

            start_time_str = "N/A"
            end_time_str = "N/A"
            duration_str = None

            if hasattr(run, "run_start") and run.run_start:
                start_time_str = run.run_start.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")

            if hasattr(run, "run_end") and run.run_end:
                end_time_str = run.run_end.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")

            total_seconds = None
            has_start = hasattr(run, "run_start") and run.run_start
            has_end = hasattr(run, "run_end") and run.run_end
            if has_start and has_end:
                total_seconds = int(
                    (run.run_end - run.run_start).total_seconds()
                )
            elif has_start:
                now_utc = datetime.now(timezone.utc)
                total_seconds = int(
                    (now_utc - run.run_start).total_seconds()
                )

            if total_seconds is not None:
                hours, remainder = divmod(total_seconds, 3600)
                minutes, seconds = divmod(remainder, 60)
                duration_str = f"{hours}h {minutes}m {seconds}s"

            pipeline_runs.append({
                "pipeline_name": getattr(run, "pipeline_name", PipelineStatus.UNKNOWN),
                "status": getattr(run, "status", PipelineStatus.UNKNOWN),
                "trigger_name": trigger_name,
                "trigger_type": trigger_type,
                "start_time": start_time_str,
                "end_time": end_time_str,
                "duration_seconds": duration_str,
                "run_id": getattr(run, "run_id", "Unknown")
            })

        continuation_token = getattr(result, "continuation_token", None)
        if not continuation_token:
            break

    logger.info(
        f"Total pipeline runs fetched: {len(pipeline_runs)}",
        extra={"custom_dimensions": {"pipeline_count": len(pipeline_runs)}},
    )
    return pipeline_runs


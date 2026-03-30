"""
Copyright (c) AtLongLast Analytics LLC

Licensed under the Apache License, Version 2.0

Project: https://github.com/AtLongLastAnalytics/vigil
Author: Robert Long
Date: 2026-03
Version: 0.1.0

File: constants.py
Description: Shared constants for Vigil, including
    pipeline status values returned by the Synapse Artifacts API.
"""


class PipelineStatus:
    """Pipeline run status values as returned by the Synapse Artifacts API."""

    SUCCEEDED = "Succeeded"
    FAILED = "Failed"
    IN_PROGRESS = "InProgress"
    UNKNOWN = "Unknown"


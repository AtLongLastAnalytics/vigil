# ── Infrastructure ────────────────────────────────────────────────────────────

variable "resource_group_name" {
  description = "Name of the existing resource group to deploy into."
  type        = string
}

variable "location" {
  description = "Azure region (e.g. eastus). Should match your Synapse workspace region."
  type        = string
}

variable "function_app_name" {
  description = "Globally unique name for the Function App (e.g. vigil-func-abc123)."
  type        = string
}

variable "runtime_storage_account_name" {
  description = "Globally unique name for the Functions runtime storage account (3-24 chars, lowercase, no hyphens)."
  type        = string
}

variable "app_insights_connection_string" {
  description = "Application Insights connection string. Leave empty to disable structured logging."
  type        = string
  default     = ""
  sensitive   = true
}

# ── Required app settings (mirrors config.py / local.settings.json) ───────────

variable "synapse_endpoint" {
  description = "SYNAPSE_ENDPOINT — e.g. https://<workspace>.dev.azuresynapse.net"
  type        = string
}

variable "acs_endpoint" {
  description = "ACS_ENDPOINT — e.g. https://<acs-resource>.communication.azure.com"
  type        = string
}

variable "sender_address" {
  description = "SENDER_ADDRESS — verified ACS sender, e.g. DoNotReply@<domain>.azurecomm.net"
  type        = string
}

variable "recipient_addresses" {
  description = "RECIPIENT_ADDRESSES — comma-separated list of report recipients."
  type        = string
  sensitive   = true
}

# ── Optional app settings (defaults match config.py) ─────────────────────────

variable "managed_identity_client_id" {
  description = "MANAGED_IDENTITY_CLIENT_ID — only needed for user-assigned managed identity."
  type        = string
  default     = ""
}

variable "hours_back" {
  description = "HOURS_BACK — hours of pipeline history to include in each report (1-720)."
  type        = number
  default     = 24
}

variable "monitor_schedule" {
  description = "MONITOR_SCHEDULE — NCRONTAB schedule for the timer trigger."
  type        = string
  default     = "0 0 12,14 * * *"
}

variable "blob_storage_account_url" {
  description = "BLOB_STORAGE_ACCOUNT_URL — reports storage account URL used for mandatory production archiving."
  type        = string
}

variable "blob_container_name" {
  description = "BLOB_CONTAINER_NAME — container within the reports storage account."
  type        = string
  default     = "reports"
}

variable "blob_folder_path" {
  description = "BLOB_FOLDER_PATH — folder path within the container."
  type        = string
  default     = "dailysnapshots"
}

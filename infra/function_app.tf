# Storage account for the Azure Functions runtime (internal state, not reports)
resource "azurerm_storage_account" "runtime" {
  name                     = var.runtime_storage_account_name
  resource_group_name      = var.resource_group_name
  location                 = var.location
  account_tier             = "Standard"
  account_replication_type = "LRS"
}

# Consumption (serverless) hosting plan — Linux
resource "azurerm_service_plan" "vigil" {
  name                = "${var.function_app_name}-plan"
  resource_group_name = var.resource_group_name
  location            = var.location
  os_type             = "Linux"
  sku_name            = "Y1"
}

# Build the app settings map, omitting optional keys when left empty
locals {
  base_settings = {
    FUNCTIONS_WORKER_RUNTIME = "python"
    SCM_DO_BUILD_DURING_DEPLOYMENT = "false"
    ENABLE_ORYX_BUILD              = "false"
    MONITOR_SCHEDULE         = var.monitor_schedule
    SYNAPSE_ENDPOINT         = var.synapse_endpoint
    ACS_ENDPOINT             = var.acs_endpoint
    SENDER_ADDRESS           = var.sender_address
    RECIPIENT_ADDRESSES      = var.recipient_addresses
    HOURS_BACK               = tostring(var.hours_back)
    BLOB_STORAGE_ACCOUNT_URL = var.blob_storage_account_url
    BLOB_CONTAINER_NAME      = var.blob_container_name
    BLOB_FOLDER_PATH         = var.blob_folder_path
  }

  optional_settings = merge(
    var.app_insights_connection_string != "" ? {
      APPLICATIONINSIGHTS_CONNECTION_STRING = var.app_insights_connection_string
    } : {},
    var.managed_identity_client_id != "" ? {
      MANAGED_IDENTITY_CLIENT_ID = var.managed_identity_client_id
    } : {},
  )

  app_settings = merge(local.base_settings, local.optional_settings)
}

resource "azurerm_linux_function_app" "vigil" {
  name                       = var.function_app_name
  resource_group_name        = var.resource_group_name
  location                   = var.location
  service_plan_id            = azurerm_service_plan.vigil.id
  storage_account_name       = azurerm_storage_account.runtime.name
  storage_account_access_key = azurerm_storage_account.runtime.primary_access_key

  identity {
    type = "SystemAssigned"
  }

  site_config {
    application_stack {
      python_version = "3.12"
    }
  }

  app_settings = local.app_settings
}

resource "azurerm_role_assignment" "runtime_storage_blob" {
  scope                = azurerm_storage_account.runtime.id
  role_definition_name = "Storage Blob Data Owner"
  principal_id         = azurerm_linux_function_app.vigil.identity[0].principal_id
}

resource "azurerm_role_assignment" "runtime_storage_queue" {
  scope                = azurerm_storage_account.runtime.id
  role_definition_name = "Storage Queue Data Contributor"
  principal_id         = azurerm_linux_function_app.vigil.identity[0].principal_id
}

resource "azurerm_role_assignment" "runtime_storage_table" {
  scope                = azurerm_storage_account.runtime.id
  role_definition_name = "Storage Table Data Contributor"
  principal_id         = azurerm_linux_function_app.vigil.identity[0].principal_id
}

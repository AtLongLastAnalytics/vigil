output "function_app_name" {
  description = "Name of the deployed Function App — use this in deploy.yml AZURE_FUNCTIONAPP_NAME."
  value       = azurerm_linux_function_app.vigil.name
}

output "function_app_url" {
  description = "Default hostname of the Function App."
  value       = "https://${azurerm_linux_function_app.vigil.default_hostname}"
}

output "managed_identity_principal_id" {
  description = "Object ID of the system-assigned managed identity — use this when assigning RBAC roles in AZURE_SETUP.md steps 6a-6c."
  value       = azurerm_linux_function_app.vigil.identity[0].principal_id
}

terraform {
  backend "azurerm" {
    resource_group_name  = "Firewall_Automation"
    storage_account_name = "firewallautomation1"
    container_name       = "tfstate"
    key                  = "dev/firewall.tfstate"
    use_oidc             = true
    use_azuread_auth     = true
  }
}

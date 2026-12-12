terraform {
  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 4.0"
    }
  }
}

provider "azurerm" {
  features {}
  resource_provider_registrations = "none"
}

variable "rule_endpoints" {
  type = map(object({
    source_addresses      = list(string)
    destination_addresses = list(string)
    destination_fqdns     = list(string)
  }))
  default = {}
}

locals {
  fw_config = jsondecode(file("${path.module}/firewall_rules.json"))
}

data "azurerm_firewall_policy" "existing" {
  name                = "Az-Irfan-Firewall-Test"
  resource_group_name = "Firewall_Automation"
}

resource "azurerm_firewall_policy_rule_collection_group" "automated" {
  name               = "rcg-automated-rules"
  firewall_policy_id = data.azurerm_firewall_policy.existing.id
  priority           = 500

  dynamic "network_rule_collection" {
    for_each = [for c in local.fw_config.network_rule_collections : c if length(c.rules) > 0]
    content {
      name     = network_rule_collection.value.name
      priority = network_rule_collection.value.priority
      action   = network_rule_collection.value.action

      dynamic "rule" {
        for_each = network_rule_collection.value.rules
        content {
          name                  = rule.value.name
          protocols             = rule.value.protocols
          destination_ports     = rule.value.destination_ports
          source_addresses      = var.rule_endpoints[rule.value.name].source_addresses
          destination_addresses = length(var.rule_endpoints[rule.value.name].destination_addresses) > 0 ? var.rule_endpoints[rule.value.name].destination_addresses : null
          destination_fqdns     = length(var.rule_endpoints[rule.value.name].destination_fqdns) > 0 ? var.rule_endpoints[rule.value.name].destination_fqdns : null
        }
      }
    }
  }

  dynamic "application_rule_collection" {
    for_each = [for c in local.fw_config.application_rule_collections : c if length(c.rules) > 0]
    content {
      name     = application_rule_collection.value.name
      priority = application_rule_collection.value.priority
      action   = application_rule_collection.value.action

      dynamic "rule" {
        for_each = application_rule_collection.value.rules
        content {
          name              = rule.value.name
          source_addresses  = var.rule_endpoints[rule.value.name].source_addresses
          destination_fqdns = var.rule_endpoints[rule.value.name].destination_fqdns

          dynamic "protocols" {
            for_each = rule.value.protocols
            content {
              type = protocols.value.type
              port = protocols.value.port
            }
          }
        }
      }
    }
  }
}

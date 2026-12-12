import argparse
import ipaddress
import json
import sys

def is_ip_or_cidr(value: str) -> bool:
    try:
        ipaddress.ip_network(value.strip(), strict=False)
        return True
    except ValueError:
        return False

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--env", required=True)
    parser.add_argument("--rule-type", required=True, choices=["network", "application"])
    parser.add_argument("--collection", required=True)
    parser.add_argument("--name", required=True)
    parser.add_argument("--source", required=True)
    parser.add_argument("--dest", required=True)
    parser.add_argument("--ports", required=True)
    parser.add_argument("--protocol", required=True)
    args = parser.parse_args()

    json_path = f"environments/{args.env}/firewall_rules.json"
    tfvars_path = f"environments/{args.env}/{args.env}.tfvars"

    with open(json_path, "r") as f:
        data = json.load(f)
    with open(tfvars_path, "r") as f:
        tfvars_content = f.read()

    if f'"{args.name}" =' in tfvars_content:
        print(f"Error: Rule '{args.name}' already exists in {tfvars_path}")
        sys.exit(1)

    sources = [s.strip() for s in args.source.split(",") if s.strip()]
    destinations = [d.strip() for d in args.dest.split(",") if d.strip()]
    ports = [p.strip() for p in args.ports.split(",") if p.strip()]

    if args.rule_type == "network":
        collection_key = "network_rule_collections"
        target_name = f"net-{args.collection}"
        if args.protocol not in ["TCP", "UDP", "Any", "ICMP"]:
            print(f"Error: Network rules require TCP, UDP, Any, or ICMP (got {args.protocol})")
            sys.exit(1)

        ip_dests = [d for d in destinations if is_ip_or_cidr(d)]
        fqdn_dests = [d for d in destinations if not is_ip_or_cidr(d)]
        if ip_dests and fqdn_dests:
            print("Error: Cannot mix IP addresses and FQDNs in the same network rule.")
            sys.exit(1)

        new_json_rule = {
            "name": args.name,
            "destination_ports": ports,
            "protocols": [args.protocol]
        }
    else:
        collection_key = "application_rule_collections"
        target_name = f"app-{args.collection}"
        if args.protocol not in ["Http", "Https", "Mssql"]:
            print(f"Error: Application rules require Http, Https, or Mssql (got {args.protocol})")
            sys.exit(1)

        ip_dests = []
        fqdn_dests = destinations

        new_json_rule = {
            "name": args.name,
            "protocols": [{"type": args.protocol, "port": int(p)} for p in ports]
        }

    target_collection = next(
        (c for c in data[collection_key] if c["name"] == target_name), None
    )
    if not target_collection:
        print(f"Error: Rule collection '{target_name}' not found in {json_path}")
        sys.exit(1)

    # 1. Update firewall_rules.json
    target_collection["rules"].append(new_json_rule)
    with open(json_path, "w") as f:
        json.dump(data, f, indent=2)
        f.write("\n")

    # 2. Update <env>.tfvars with source and destination
    marker = "# END_ENDPOINTS"
    if marker not in tfvars_content:
        print(f"Error: Marker '{marker}' not found in {tfvars_path}")
        sys.exit(1)

    hcl_entry = (
        f'  "{args.name}" = {{\n'
        f'    source_addresses      = {json.dumps(sources)}\n'
        f'    destination_addresses = {json.dumps(ip_dests)}\n'
        f'    destination_fqdns     = {json.dumps(fqdn_dests)}\n'
        f'  }}\n'
        f'  {marker}'
    )
    tfvars_content = tfvars_content.replace(f"  {marker}", hcl_entry, 1)
    with open(tfvars_path, "w") as f:
        f.write(tfvars_content)

    print(f"Updated {json_path} (ports/protocol) and {tfvars_path} (source/destination) for '{args.name}'")

if __name__ == "__main__":
    main()

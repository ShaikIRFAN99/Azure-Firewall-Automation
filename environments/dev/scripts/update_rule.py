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
    parser.add_argument("--name", required=True)
    parser.add_argument("--source", required=True)
    parser.add_argument("--dest", required=True)
    parser.add_argument("--ports", required=True)
    parser.add_argument("--protocol", required=True)
    args = parser.parse_args()

    file_path = f"environments/{args.env}/firewall_rules.json"
    with open(file_path, "r") as f:
        data = json.load(f)

    rules = data["network_rule_collections"][0]["rules"]

    if any(r["name"] == args.name for r in rules):
        print(f"Error: Rule '{args.name}' already exists in {file_path}")
        sys.exit(1)

    new_rule = {
        "name": args.name,
        "source_addresses": [s.strip() for s in args.source.split(",")],
        "destination_ports": [p.strip() for p in args.ports.split(",")],
        "protocols": [args.protocol]
    }

    if is_ip_or_cidr(args.dest):
        new_rule["destination_addresses"] = [args.dest.strip()]
        new_rule["destination_fqdns"] = []
        print(f"Detected IP/CIDR: {args.dest}")
    else:
        new_rule["destination_addresses"] = []
        new_rule["destination_fqdns"] = [args.dest.strip()]
        print(f"Detected FQDN: {args.dest}")

    rules.append(new_rule)

    with open(file_path, "w") as f:
        json.dump(data, f, indent=2)
        f.write("\n")

    print(f"Added rule '{args.name}' to {file_path}")

if __name__ == "__main__":
    main()

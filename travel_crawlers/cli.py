"""Dispatch travel-crawl <agency> <command> [agency command options]."""

import argparse
import json
import sys

from travel_crawlers.registry import AGENCIES, get_agency


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    parser = argparse.ArgumentParser(
        prog="travel-crawl",
        description="Travel agency crawlers using your existing Chrome CDP session.",
        epilog="Examples: travel-crawl list; travel-crawl tahagasht tours --help",
    )
    parser.add_argument("agency", nargs="?", help="Registered agency slug, or 'list'")
    parser.add_argument("command", nargs="?", help="Agency command; use <agency> --help for its commands")
    if not argv or argv[0] in ("-h", "--help"):
        parser.print_help()
        return 0
    if argv[0] == "catalog":
        from travel_crawlers.catalog_cli import main as catalog_main
        return catalog_main(argv[1:])
    if argv[0] == "list":
        listing = argparse.ArgumentParser(prog="travel-crawl list")
        listing.add_argument("--json", action="store_true")
        args = listing.parse_args(argv[1:])
        rows = [{"slug": a.slug, "name": a.name, "origin": a.origin,
                 "commands": list(a.commands)} for a in AGENCIES.values()]
        if args.json:
            print(json.dumps(rows, ensure_ascii=False))
        else:
            for row in rows:
                print(f"{row['slug']}  {row['name']}  {row['origin']}")
        return 0
    try:
        agency = get_agency(argv[0])
    except ValueError as exc:
        parser.error(str(exc))
    command_parser = argparse.ArgumentParser(
        prog=f"travel-crawl {agency.slug}", description=f"{agency.name} — {agency.origin}",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="Commands:\n" + "\n".join(f"  {name:17} {spec.description}" for name, spec in agency.commands.items()),
    )
    command_parser.add_argument("command", nargs="?", choices=list(agency.commands))
    if len(argv) == 1 or argv[1] in ("-h", "--help"):
        command_parser.print_help()
        return 0
    command = command_parser.parse_args(argv[1:2]).command
    return agency.commands[command].run(argv[2:])

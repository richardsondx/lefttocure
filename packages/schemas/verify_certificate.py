"""Verify a certificate file. Exit 0 on a good cert, exit 1 on tamper."""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from certificate import verify_certificate  # noqa: E402


def main():
    p = argparse.ArgumentParser(description="Verify a LeftToCure certificate")
    p.add_argument("cert_file")
    args = p.parse_args()
    cert = json.loads(Path(args.cert_file).read_text(encoding="utf-8"))
    ok, reason = verify_certificate(cert)
    print(f"valid={ok} reason={reason} stage={cert.get('stage')} mock={cert.get('mock')}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())

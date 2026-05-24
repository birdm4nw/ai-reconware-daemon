"""
Create a ReconWare admin user with TOTP 2FA.
Generates a QR code to scan with Google Authenticator / Authy.

Usage:
  python create_user.py --username admin --password <your-password>
"""
import argparse
import sys
import pyotp
import qrcode

from backend.app import create_app
from backend.extensions import db
from backend.models import User


def main():
    parser = argparse.ArgumentParser(description="Create ReconWare user with TOTP")
    parser.add_argument("--username", required=True)
    parser.add_argument("--password", required=True)
    args = parser.parse_args()

    app = create_app()
    with app.app_context():
        # Check if user exists
        existing = User.query.filter_by(username=args.username).first()
        if existing:
            print(f"User '{args.username}' already exists. Delete it first if you want to recreate.")
            sys.exit(1)

        # Generate TOTP secret
        totp_secret = pyotp.random_base32()

        # Create user
        user = User(username=args.username, totp_secret=totp_secret)
        user.set_password(args.password)
        db.session.add(user)
        db.session.commit()

        # Generate QR code
        totp_uri = user.get_totp_uri()
        qr = qrcode.QRCode(version=1, box_size=8, border=2)
        qr.add_data(totp_uri)
        qr.make(fit=True)

        print(f"\n{'='*50}")
        print(f"  User created: {args.username}")
        print(f"  TOTP Secret:  {totp_secret}")
        print(f"{'='*50}")
        print(f"\nScan this QR code with your authenticator app:\n")
        qr.print_ascii(invert=True)
        print(f"\nOr enter this secret manually: {totp_secret}")
        print(f"URI: {totp_uri}\n")

        # Also save QR as image
        img = qr.make_image(fill_color="black", back_color="white")
        qr_path = f"totp_qr_{args.username}.png"
        img.save(qr_path)
        print(f"QR code also saved to: {qr_path}")


if __name__ == "__main__":
    main()

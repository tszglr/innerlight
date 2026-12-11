# axiom_harmony_sharing.py
# Secure File Sharing Extension for Axiom Harmony Protocol
#
# Fixed December 11, 2026, together with axiom_harmony_omega.py: the key is
# built the same way as omega's (up to 9 digits after the dot, built in UTC),
# and records made before the fix still open.

import json
import base64
from datetime import datetime
from cryptography.hazmat.primitives import hashes, padding
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
import hashlib
import secrets

from axiom_harmony_omega import AxiomHarmonyProtocol, seed_for, KEY_ZONE

class AxiomHarmonySharing:
    def __init__(self, birth_input):
        self.birth_input = birth_input  # e.g., "07/12/1975+2025-03-31 14:33:45.273849123"
        self.seed = self._generate_seed(birth_input)
        self.fingerprint = self._create_ethereal_fingerprint()
        self.key = self._derive_key()

    def _generate_seed(self, birth_input):
        # Built the same way as omega: in UTC, up to 9 digits after the dot.
        return seed_for(birth_input, KEY_ZONE)

    def _derive_key(self):
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=self.fingerprint.encode()[:16],
            iterations=100000,
        )
        return kdf.derive(self.seed.encode())

    def _create_ethereal_fingerprint(self):
        components = [
            f"NSBD-{hashlib.sha3_256(self.seed.encode()).hexdigest()}",
            f"MDNR-{hashlib.blake2b(self.seed.encode()).hexdigest()}",
            f"ICNG-{hashlib.sha256(self.seed.encode()).hexdigest()}",
            f"MYGL-{hashlib.sha3_512(self.seed.encode()).hexdigest()}",
            f"KBLH-{hashlib.sha384(self.seed.encode()).hexdigest()}"
        ]
        return "::".join(components)

    def _encrypt_segment(self, plaintext):
        nonce = secrets.token_bytes(12)
        ciphertext = AESGCM(self.key).encrypt(nonce, plaintext.encode(), b"AHP-SHARING-AES256-GCM-v1")
        payload = {
            "version": "AHP-SHARING-AES256-GCM-v1",
            "nonce": base64.urlsafe_b64encode(nonce).decode(),
            "ciphertext": base64.urlsafe_b64encode(ciphertext).decode(),
        }
        return base64.urlsafe_b64encode(json.dumps(payload, separators=(",", ":")).encode()).decode()

    def _decrypt_segment(self, ciphertext):
        # Sharing and omega make the same key from the same birth_input, so
        # omega's reader opens sharing's records too, including records made
        # before the fix (it tries the old keys when the UTC key does not fit).
        if not hasattr(self, "_reader"):
            self._reader = AxiomHarmonyProtocol(self.birth_input)
        return self._reader._decrypt_segment(ciphertext)

    def create_shareable_package(self, records, authorized_categories, recipient_id):
        encrypted_records = {}
        for category in authorized_categories:
            if category in records:
                encrypted_records[category] = self._encrypt_segment(records[category])

        package = {
            "recipient_id": recipient_id,
            "timestamp": datetime.utcnow().isoformat(),
            "fingerprint": self.fingerprint,
            "encrypted_data": encrypted_records
        }

        package_json = json.dumps(package)
        share_key = secrets.token_bytes(32)
        nonce = secrets.token_bytes(12)
        ciphertext = AESGCM(share_key).encrypt(nonce, package_json.encode(), b"AHP-SHARE-PACKAGE-v1")
        encrypted_package = {
            "version": "AHP-SHARE-PACKAGE-v1",
            "nonce": base64.urlsafe_b64encode(nonce).decode(),
            "ciphertext": base64.urlsafe_b64encode(ciphertext).decode(),
        }

        return {
            "package": base64.urlsafe_b64encode(json.dumps(encrypted_package, separators=(",", ":")).encode()).decode(),
            "share_key": base64.urlsafe_b64encode(share_key).decode()
        }

    def receive_shared_package(self, package_data, share_key):
        share_key = base64.urlsafe_b64decode(share_key)
        data = base64.urlsafe_b64decode(package_data)
        try:
            encrypted_package = json.loads(data.decode())
            package_json = AESGCM(share_key).decrypt(
                base64.urlsafe_b64decode(encrypted_package["nonce"]),
                base64.urlsafe_b64decode(encrypted_package["ciphertext"]),
                encrypted_package["version"].encode(),
            ).decode()
        except (UnicodeDecodeError, json.JSONDecodeError, KeyError):
            iv, ciphertext = data[:16], data[16:]
            cipher = Cipher(algorithms.AES(share_key), modes.CBC(iv))
            decryptor = cipher.decryptor()
            padded_data = decryptor.update(ciphertext) + decryptor.finalize()
            unpadder = padding.PKCS7(128).unpadder()
            package_json = (unpadder.update(padded_data) + unpadder.finalize()).decode()

        package = json.loads(package_json)
        encrypted_records = package["encrypted_data"]
        decrypted_records = {}
        for category, ciphertext in encrypted_records.items():
            decrypted_records[category] = self._decrypt_segment(ciphertext)

        return {
            "recipient_id": package["recipient_id"],
            "timestamp": package["timestamp"],
            "fingerprint": package["fingerprint"],
            "decrypted_records": decrypted_records
        }

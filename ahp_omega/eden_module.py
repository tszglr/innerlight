# eden_module.py
# Enhanced Deterministic Encryption Nexus (E.D.E.N.) for Axiom Harmony Protocol

import asyncio
import hashlib
import random
from datetime import datetime
from zenisys_voice_engine import ZenisysVoiceEngine
from axiom_harmony_omega import AxiomHarmonyProtocol
from axiom_harmony_sharing import AxiomHarmonySharing

class EdenModule:
    """
    Enhanced Deterministic Encryption Nexus (E.D.E.N.)
    Manages mental health crisis support, professional pairing, and therapy coordination
    with a unique encryption system inspired by ancestral knowledge systems.
    """

    def __init__(self, birth_input):
        self.birth_input = birth_input  # e.g., "07/12/1975+2025-03-31 14:33:45.273849123"
        self.ahp = AxiomHarmonyProtocol(birth_input)
        self.sharer = AxiomHarmonySharing(birth_input)
        self.voice_engine = ZenisysVoiceEngine()
        # Mock provider database (to be replaced with provider_database.py)
        self.providers = {
            "provider123": {"name": "Dr. Jane Smith", "specialty": "Cognitive Behavioral Therapy"},
            "provider456": {"name": "Dr. John Doe", "specialty": "Trauma Counseling"}
        }
        self.session_logs = []
        self.crypto_sequence = self._ancestral_crypto_sequence()

    def _ancestral_crypto_sequence(self):
        """Returns a randomized symbolic descriptor path for display only."""
        layers = [
            "ANKH",         # African Origin
            "MEDU_NETJER",  # Egyptian sacred script encryption
            "I_CHING",      # Chinese hexagram mapping logic
            "AES256",
            "RSA4096"
        ]
        random.shuffle(layers)
        return layers

    def encrypt(self, data):
        """
        Encrypts data using a multi-layered approach, integrating with AxiomHarmonyProtocol.
        """
        if not isinstance(data, str):
            return {"status": "Rejected", "reason": "Input data must be a string."}

        # Use AxiomHarmonyProtocol to encrypt the data
        encrypted_data = self.ahp._encrypt_segment(data)
        data_fingerprint = hashlib.sha256(data.encode("utf-8")).hexdigest()[:16]

        final_payload = f"EDEN:v1:{encrypted_data}"
        return {
            "status": "Success",
            "encrypted": final_payload,
            "data_fingerprint": data_fingerprint,
            "layers": list(self.crypto_sequence)
        }

    def decrypt(self, encrypted_payload):
        """
        Decrypts an EDEN-encrypted payload.
        """
        try:
            # Extract the encrypted data from the payload
            if encrypted_payload.startswith("EDEN:v1:"):
                _, _, encrypted_data = encrypted_payload.split(":", 2)
            elif encrypted_payload.startswith("EDEN<"):
                # June 2026 backup records look like EDEN<birth input>:<record>.
                # The birth input has colons in its time (14:33:45), so the record
                # starts after the first ">:", not after the first ":".
                # (Fixed December 16, 2026.)
                end = encrypted_payload.find(">:")
                if end < 0:
                    return {"status": "Error", "reason": "Invalid EDEN payload format"}
                encrypted_data = encrypted_payload[end + 2:]
            else:
                return {"status": "Error", "reason": "Invalid EDEN payload format"}
            
            # Decrypt using AxiomHarmonyProtocol
            decrypted_data = self.ahp._decrypt_segment(encrypted_data)
            return {
                "status": "Success",
                "decrypted": decrypted_data
            }
        except Exception as e:
            return {"status": "Error", "reason": f"Decryption failed: {str(e)}"}

    async def assess_mental_health(self, user_input=None):
        """Assess the user's mental health state and distress level."""
        self.voice_engine.detect_distress(user_input=user_input)
        distress_level = self.voice_engine.distress_level
        return {
            "distress_level": distress_level,
            "recommendation": "Immediate therapy session" if distress_level > 7 else "Schedule with a professional"
        }

    def pair_with_professional(self, distress_level):
        """Pair the user with a competent professional based on distress level."""
        if distress_level > 7:
            provider_id = "provider456"  # Trauma Counseling
        else:
            provider_id = "provider123"  # CBT
        return provider_id, self.providers[provider_id]

    async def conduct_therapy_session(self, genre="ambient", duration=5):
        """Conduct a therapy session and log the results."""
        await self.voice_engine.therapy_session(genre=genre, duration=duration)
        session_log = {
            "timestamp": datetime.now().isoformat(),
            "distress_level": self.voice_engine.distress_level,
            "genre": genre,
            "duration": duration
        }
        # Encrypt the session log
        encrypted_log = self.encrypt(str(session_log))
        if encrypted_log["status"] != "Success":
            return {"status": "Error", "message": "Failed to encrypt session log"}
        self.session_logs.append(encrypted_log)
        return session_log

    def share_session_with_provider(self, provider_id):
        """Share the latest session log with the paired provider."""
        if not self.session_logs:
            return {"status": "error", "message": "No session logs available"}
        latest_log = self.session_logs[-1]
        decrypted_log = self.decrypt(latest_log["encrypted"])
        if decrypted_log["status"] != "Success":
            return {"status": "error", "message": "Failed to decrypt session log"}
        package = self.sharer.create_shareable_package(
            records={"session_log": decrypted_log["decrypted"]},
            authorized_categories=["session_log"],
            recipient_id=provider_id
        )
        return package

    def get_session_history(self):
        """Retrieve the user's session history (decrypted)."""
        history = []
        for log in self.session_logs:
            decrypted_log = self.decrypt(log["encrypted"])
            if decrypted_log["status"] == "Success":
                history.append(decrypted_log["decrypted"])
        return history

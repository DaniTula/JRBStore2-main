from pathlib import Path

import firebase_admin
from firebase_admin import credentials, firestore
from django.utils import timezone

_firebase_app = None
_db = None


def get_db():
    """
    Devuelve una instancia de Firestore.
    Inicializa Firebase solo la primera vez que se llama.
    """
    global _firebase_app, _db

    if _db is not None:
        return _db

    base_dir = Path(__file__).resolve().parent
    cred_path = base_dir / "firebase-key.json"

    if not cred_path.exists():
        raise FileNotFoundError(
            f"No se encontró el archivo de credenciales de Firebase: {cred_path}"
        )

    cred = credentials.Certificate(str(cred_path))
    _firebase_app = firebase_admin.initialize_app(cred)
    _db = firestore.client()
    return _db

def sync_user_to_firestore(user, profile=None):
    """
    Sincroniza los datos básicos del usuario a la colección 'users' en Firestore.
    El ID del documento será el ID del usuario en Django.
    """
    db = get_db()
    doc_ref = db.collection("users").document(str(user.id))

    data = {
        "username": user.username,
        "email": user.email,
        "first_name": user.first_name,
        "last_name": user.last_name,
        "updated_at": timezone.now(),
    }

    if profile is not None:
        data["rut"] = getattr(profile, "rut", "")
        data["phone"] = getattr(profile, "phone", "")
        data["display_name"] = getattr(profile, "display_name", "")

    # merge=True para no borrar otros campos que puedas agregar después
    doc_ref.set(data, merge=True)

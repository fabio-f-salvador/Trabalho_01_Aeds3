"""API de compatibilidade. A interface principal está em app.py."""

from app import PainelRota, iniciar_aplicativo

Aplicacao = PainelRota
abrir_interface = iniciar_aplicativo


if __name__ == "__main__":
    abrir_interface()

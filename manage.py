#!/usr/bin/env python
"""Django's command-line utility for administrative tasks."""
import os
import sys


def main():
    """Run administrative tasks."""
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'PTEA_Ventes.settings')
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Are you sure it's installed and "
            "available on your PYTHONPATH environment variable? Did you "
            "forget to activate a virtual environment?"
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == '__main__':
    main()


# Pour tester l'envoi d'emails

from boutique.utils.email_utils import EmailService
from boutique.models import Commande, Client

# Test d'envoi simple
EmailService.send_html_email(
    subject="Test Email",
    template_name="test",
    context={"message": "Ceci est un test"},
    to_emails=["lbrtel@gmail.com"]
)

# Test de confirmation de commande
commande = Commande.objects.first()
if commande:
    EmailService.envoyer_confirmation_commande(commande)

# Test email de bienvenue
client = Client.objects.first()
if client:
    EmailService.envoyer_bienvenue(client)    

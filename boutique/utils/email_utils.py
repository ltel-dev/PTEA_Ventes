# boutique/utils/email_utils.py
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from django.conf import settings
from django.urls import reverse
import logging

logger = logging.getLogger(__name__)

class EmailService:
    """Service d'envoi d'emails"""
    
    @staticmethod
    def send_html_email(subject, template_name, context, to_emails, from_email=None):
        """
        Envoie un email HTML avec version texte automatique
        """
        try:
            # Définir l'expéditeur par défaut
            if from_email is None:
                from_email = settings.DEFAULT_FROM_EMAIL
            
            # Ajouter le contexte commun
            context.update({
                'INRA - PTEA': settings.SITE_NAME,
                'https://ptea.antilles.hub.inrae.fr/': settings.SITE_URL,
                'cindy.reson@inrae.fr': settings.CONTACT_EMAIL,
            })
            
            # Rendre le template HTML
            html_content = render_to_string(f'emails/{template_name}.html', context)
            
            # Créer une version texte simple
            text_content = strip_tags(html_content)
            
            # Créer l'email
            email = EmailMultiAlternatives(
                subject=subject,
                body=text_content,
                from_email=from_email,
                to=to_emails if isinstance(to_emails, list) else [to_emails]
            )
            
            # Ajouter la version HTML
            email.attach_alternative(html_content, "text/html")
            
            # Envoyer l'email
            email.send()
            
            logger.info(f"Email envoyé avec succès à {to_emails}")
            return True
            
        except Exception as e:
            logger.error(f"Erreur lors de l'envoi de l'email à {to_emails}: {str(e)}")
            return False
    
    @staticmethod
    def envoyer_confirmation_commande(commande):
        """
        Envoie un email de confirmation de commande
        """
        subject = f"Confirmation de votre commande #{commande.id} - {settings.SITE_NAME}"
        
        context = {
            'commande': commande,
            'client': commande.client,
        }
        
        return EmailService.send_html_email(
            subject=subject,
            template_name='commande_confirmee',
            context=context,
            to_emails=[commande.client.email]
        )
    
    @staticmethod
    def envoyer_commande_expediee(commande, tracking_number=None):
        """
        Envoie un email quand la commande est expédiée
        """
        subject = f"Votre commande #{commande.id} est en route ! - {settings.SITE_NAME}"
        
        context = {
            'commande': commande,
            'client': commande.client,
            'tracking_number': tracking_number or 'Non disponible',
            'tracking_url': f"https://www.laposte.fr/outils/suivre-vos-envois?code={tracking_number}" if tracking_number else '#',
            'expedition_date': commande.date_expedition if hasattr(commande, 'date_expedition') else None,
            'date_livraison_estimee': commande.date_livraison_estimee if hasattr(commande, 'date_livraison_estimee') else None,
        }
        
        return EmailService.send_html_email(
            subject=subject,
            template_name='commande_expediee',
            context=context,
            to_emails=[commande.client.email]
        )
    
    @staticmethod
    def envoyer_bienvenue(client):
        """
        Envoie un email de bienvenue après inscription
        """
        subject = f"Bienvenue sur {settings.SITE_NAME} !"
        
        context = {
            'client': client,
        }
        
        return EmailService.send_html_email(
            subject=subject,
            template_name='bienvenue',
            context=context,
            to_emails=[client.email]
        )
    
    @staticmethod
    def envoyer_contact_form(nom, email, sujet, message):
        """
        Envoie un email depuis le formulaire de contact
        """
        subject = f"[Contact] {sujet}"
        
        context = {
            'nom': nom,
            'email': email,
            'sujet': sujet,
            'message': message,
        }
        
        return EmailService.send_html_email(
            subject=subject,
            template_name='contact_form',
            context=context,
            to_emails=[settings.CONTACT_EMAIL],
            from_email=email
        )
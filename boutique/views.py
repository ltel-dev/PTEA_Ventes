# boutique/views.py
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q
from .models import Animal, Produit, Categorie, Commande, LigneCommande, Client
from .forms import ClientForm, CommandeForm
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import login, authenticate

from .utils.email_utils import EmailService
import logging

logger = logging.getLogger(__name__)



def accueil(request):
    animaux_recents = Animal.objects.filter(statut='disponible').order_by('-date_ajout')[:6]
    produits_recents = Produit.objects.filter(disponible=True).order_by('-date_ajout')[:6]
    categories = Categorie.objects.all()
    
    context = {
        'animaux_recents': animaux_recents,
        'produits_recents': produits_recents,
        'categories': categories,
    }
    return render(request, 'boutique/accueil.html', context)

def liste_animaux(request):
    animaux = Animal.objects.filter(statut='disponible')
    categories = Categorie.objects.all()
    
    # Filtres
    categorie_id = request.GET.get('categorie')
    if categorie_id:
        animaux = animaux.filter(categorie_id=categorie_id)
    
    race = request.GET.get('race')
    if race:
        animaux = animaux.filter(race__icontains=race)
    
    prix_min = request.GET.get('prix_min')
    if prix_min:
        animaux = animaux.filter(prix__gte=prix_min)
    
    prix_max = request.GET.get('prix_max')
    if prix_max:
        animaux = animaux.filter(prix__lte=prix_max)
    
    context = {
        'animaux': animaux,
        'categories': categories,
    }
    return render(request, 'boutique/liste_animaux.html', context)

def detail_animal(request, animal_id):
    animal = get_object_or_404(Animal, id=animal_id)
    animaux_similaires = Animal.objects.filter(
        categorie=animal.categorie, 
        statut='disponible'
    ).exclude(id=animal.id)[:4]
    
    context = {
        'animal': animal,
        'animaux_similaires': animaux_similaires,
    }
    return render(request, 'boutique/detail_animal.html', context)

def liste_produits(request):
    produits = Produit.objects.filter(disponible=True, stock__gt=0)
    categories = Categorie.objects.all()
    
    categorie_id = request.GET.get('categorie')
    if categorie_id:
        produits = produits.filter(categorie_id=categorie_id)
    
    recherche = request.GET.get('recherche')
    if recherche:
        produits = produits.filter(
            Q(nom__icontains=recherche) | Q(description__icontains=recherche)
        )
    
    context = {
        'produits': produits,
        'categories': categories,
    }
    return render(request, 'boutique/liste_produits.html', context)

def detail_produit(request, produit_id):
    produit = get_object_or_404(Produit, id=produit_id)
    produits_similaires = Produit.objects.filter(
        categorie=produit.categorie, 
        disponible=True
    ).exclude(id=produit.id)[:4]
    
    context = {
        'produit': produit,
        'produits_similaires': produits_similaires,
    }
    return render(request, 'boutique/detail_produit.html', context)


def supprimer_du_panier(request, key):
    panier = request.session.get('panier', {})
    if key in panier:
        del panier[key]
        request.session['panier'] = panier
        messages.success(request, "Article retiré du panier")
    return redirect('voir_panier')

def inscription(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            Client.objects.create(
                user=user,
                nom=request.POST.get('nom'),
                prenom=request.POST.get('prenom'),
                email=user.email,
                telephone=request.POST.get('telephone'),
                adresse=request.POST.get('adresse'),
                code_postal=request.POST.get('code_postal'),
                ville=request.POST.get('ville')
            )
            login(request, user)
            messages.success(request, "Inscription réussie !")
            return redirect('accueil')
    else:
        form = UserCreationForm()
    
    return render(request, 'boutique/inscription.html', {'form': form})

@login_required
def passer_commande(request):
    client = Client.objects.get(user=request.user)
    panier = request.session.get('panier', {})
    
    if not panier:
        messages.error(request, "Votre panier est vide")
        return redirect('liste_produits')
    
    if request.method == 'POST':
        form = CommandeForm(request.POST)
        if form.is_valid():
            commande = Commande.objects.create(
                client=client,
                adresse_livraison=form.cleaned_data['adresse_livraison'],
                notes=form.cleaned_data.get('notes', ''),
                date_livraison_souhaitee=form.cleaned_data.get('date_livraison_souhaitee')
            )
            
            total = 0
            for key, item in panier.items():
                if item['type'] == 'animal':
                    animal = Animal.objects.get(id=item['id'])
                    if animal.statut == 'disponible':
                        LigneCommande.objects.create(
                            commande=commande,
                            type_produit='animal',
                            animal=animal,
                            quantite=1,
                            prix_unitaire=animal.prix
                        )
                        animal.statut = 'reserve'
                        animal.save()
                        total += animal.prix
                else:
                    produit = Produit.objects.get(id=item['id'])
                    if produit.disponible and produit.stock >= item['quantite']:
                        LigneCommande.objects.create(
                            commande=commande,
                            type_produit='produit',
                            produit=produit,
                            quantite=item['quantite'],
                            prix_unitaire=produit.prix_unitaire
                        )
                        produit.stock -= item['quantite']
                        if produit.stock == 0:
                            produit.disponible = False
                        produit.save()
                        total += produit.prix_unitaire * item['quantite']
            
            commande.montant_total = total
            commande.save()
            
            # Vider le panier
            request.session['panier'] = {}
            
            messages.success(request, f"Commande #{commande.id} enregistrée avec succès!")
            return redirect('mes_commandes')
    else:
        form = CommandeForm(initial={
            'adresse_livraison': client.adresse,
            'code_postal': client.code_postal,
            'ville': client.ville
        })
    
    context = {
        'form': form,
        'panier': panier,
    }
    return render(request, 'boutique/passer_commande.html', context)

@login_required
def mes_commandes(request):
    client = Client.objects.get(user=request.user)
    commandes = Commande.objects.filter(client=client).order_by('-date_commande')
    return render(request, 'boutique/mes_commandes.html', {'commandes': commandes})

# boutique/views.py

def supprimer_du_panier(request, key):
    """
    Affiche la page de confirmation avant suppression
    """
    panier = request.session.get('panier', {})
    
    if key in panier:
        item = panier[key]
        # Récupérer l'objet complet pour afficher les détails
        if item['type'] == 'animal':
            try:
                item['objet'] = Animal.objects.get(id=item['id'])
            except Animal.DoesNotExist:
                del panier[key]
                request.session['panier'] = panier
                return redirect('voir_panier')
        else:
            try:
                item['objet'] = Produit.objects.get(id=item['id'])
            except Produit.DoesNotExist:
                del panier[key]
                request.session['panier'] = panier
                return redirect('voir_panier')
        
        # Suggestions d'articles similaires
        suggestions = []
        if item['type'] == 'animal':
            suggestions = Animal.objects.filter(
                categorie=item['objet'].categorie,
                statut='disponible'
            ).exclude(id=item['id'])[:3]
        else:
            suggestions = Produit.objects.filter(
                categorie=item['objet'].categorie,
                disponible=True
            ).exclude(id=item['id'])[:3]
        
        context = {
            'item': item,
            'key': key,
            'suggestions': suggestions,
        }
        return render(request, 'boutique/supprimer_du_panier.html', context)
    
    # Si la clé n'existe pas, rediriger vers le panier
    messages.warning(request, "Cet article n'est plus dans votre panier.")
    return redirect('voir_panier')

def supprimer_du_panier_confirme(request, key):
    """
    Supprime définitivement l'article du panier
    """
    panier = request.session.get('panier', {})
    
    if key in panier:
        # Récupérer le nom pour le message
        nom_article = panier[key]['nom']
        
        # Supprimer l'article
        del panier[key]
        request.session['panier'] = panier
        
        messages.success(request, f"'{nom_article}' a été retiré de votre panier.")
        
        # Vérifier si le panier est maintenant vide
        if not panier:
            return render(request, 'boutique/panier_vide.html', {
                'produits_populaires': Produit.objects.filter(disponible=True)[:4]
            })
        
        # Calculer le nouveau total
        total_restant = 0
        for k, v in panier.items():
            total_restant += float(v['prix']) * v['quantite']
        
        context = {
            'panier_restant': panier,
            'total_restant': total_restant,
        }
        return render(request, 'boutique/supprimer_confirme.html', context)
    
    messages.error(request, "Une erreur est survenue lors de la suppression.")
    return redirect('voir_panier')

def vider_panier(request):
    """
    Vide complètement le panier
    """
    if request.method == 'POST':
        request.session['panier'] = {}
        messages.success(request, "Votre panier a été vidé.")
        return redirect('liste_produits')
    
    # Page de confirmation pour vider le panier
    panier = request.session.get('panier', {})
    context = {
        'panier': panier,
        'total': sum(float(v['prix']) * v['quantite'] for v in panier.values())
    }
    return render(request, 'boutique/vider_panier_confirmation.html', context)

def mettre_a_jour_quantite(request, key):
    """
    Met à jour la quantité d'un produit dans le panier
    """
    if request.method == 'POST':
        nouvelle_quantite = int(request.POST.get('quantite', 1))
        panier = request.session.get('panier', {})
        
        if key in panier and panier[key]['type'] == 'produit':
            # Vérifier le stock disponible
            try:
                produit = Produit.objects.get(id=panier[key]['id'])
                if nouvelle_quantite <= produit.stock and nouvelle_quantite > 0:
                    panier[key]['quantite'] = nouvelle_quantite
                    messages.success(request, "Quantité mise à jour.")
                else:
                    messages.error(request, "Quantité non disponible en stock.")
            except Produit.DoesNotExist:
                messages.error(request, "Produit non trouvé.")
            
            request.session['panier'] = panier
    
    return redirect('voir_panier')
    
# boutique/views.py

def voir_panier(request):
    """
    Affiche le contenu du panier
    """
    panier = request.session.get('panier', {})
    lignes = {}
    total = 0
    
    for key, item in panier.items():
        if item['type'] == 'animal':
            try:
                animal = Animal.objects.get(id=item['id'])
                if animal.statut != 'disponible':
                    continue
                item['objet'] = animal
                item['prix'] = float(animal.prix)  # S'assurer que c'est un float
                lignes[key] = item
                total += float(animal.prix)
            except Animal.DoesNotExist:
                continue
        else:  # produit
            try:
                produit = Produit.objects.get(id=item['id'])
                if not produit.disponible or produit.stock < item['quantite']:
                    continue
                item['objet'] = produit
                item['prix'] = float(produit.prix_unitaire)
                lignes[key] = item
                total += float(produit.prix_unitaire) * item['quantite']
                item['sous_total'] = float(produit.prix_unitaire) * item['quantite']
            except Produit.DoesNotExist:
                continue
    
    context = {
        'lignes': lignes,  # Maintenant c'est un dictionnaire avec les clés originales
        'total': total,
    }
    return render(request, 'boutique/panier.html', context)    
    
 # boutique/views.py

def mettre_a_jour_quantite(request, key):
    """
    Met à jour la quantité d'un produit dans le panier
    """
    if request.method == 'POST':
        nouvelle_quantite = int(request.POST.get('quantite', 1))
        panier = request.session.get('panier', {})
        
        if key in panier and panier[key]['type'] == 'produit':
            # Vérifier le stock disponible
            try:
                produit = Produit.objects.get(id=panier[key]['id'])
                if nouvelle_quantite <= produit.stock and nouvelle_quantite > 0:
                    panier[key]['quantite'] = nouvelle_quantite
                    messages.success(request, "Quantité mise à jour.")
                else:
                    messages.error(request, f"Quantité non disponible. Stock maximum: {produit.stock}")
            except Produit.DoesNotExist:
                messages.error(request, "Produit non trouvé.")
                del panier[key]
            
            request.session['panier'] = panier
    
    return redirect('voir_panier')
    
    
# boutique/views.py

def supprimer_du_panier(request, key):
    """
    Supprime un article du panier
    """
    panier = request.session.get('panier', {})
    
    if key in panier:
        item = panier[key]
        nom_article = item['nom']
        
        # Supprimer l'article
        del panier[key]
        request.session['panier'] = panier
        
        messages.success(request, f"'{nom_article}' a été retiré de votre panier.")
    else:
        messages.error(request, "Cet article n'est plus dans votre panier.")
    
    return redirect('voir_panier')
    
    
# boutique/views.py (partie commande mise à jour)


@login_required
def passer_commande(request):
    """
    Valide la commande et envoie un email de confirmation
    """
    client = get_object_or_404(Client, user=request.user)
    panier = request.session.get('panier', {})
    
    if not panier:
        messages.error(request, "Votre panier est vide")
        return redirect('liste_produits')
    
    if request.method == 'POST':
        form = CommandeForm(request.POST)
        if form.is_valid():
            try:
                # Créer la commande
                commande = Commande.objects.create(
                    client=client,
                    adresse_livraison=form.cleaned_data['adresse_livraison'],
                    notes=form.cleaned_data.get('notes', ''),
                    date_livraison_souhaitee=form.cleaned_data.get('date_livraison_souhaitee')
                )
                
                total = 0
                # Traiter chaque article du panier
                for key, item in panier.items():
                    if item['type'] == 'animal':
                        animal = get_object_or_404(Animal, id=item['id'])
                        if animal.statut == 'disponible':
                            LigneCommande.objects.create(
                                commande=commande,
                                type_produit='animal',
                                animal=animal,
                                quantite=1,
                                prix_unitaire=animal.prix
                            )
                            animal.statut = 'reserve'
                            animal.save()
                            total += animal.prix
                    else:
                        produit = get_object_or_404(Produit, id=item['id'])
                        quantite = item['quantite']
                        if produit.disponible and produit.stock >= quantite:
                            LigneCommande.objects.create(
                                commande=commande,
                                type_produit='produit',
                                produit=produit,
                                quantite=quantite,
                                prix_unitaire=produit.prix_unitaire
                            )
                            produit.stock -= quantite
                            if produit.stock == 0:
                                produit.disponible = False
                            produit.save()
                            total += produit.prix_unitaire * quantite
                
                # Mettre à jour le total de la commande
                commande.montant_total = total
                commande.save()
                
                # Vider le panier
                request.session['panier'] = {}
                
                # Envoyer l'email de confirmation
                try:
                    email_sent = EmailService.envoyer_confirmation_commande(commande)
                    if email_sent:
                        messages.success(request, f"Commande #{commande.id} enregistrée ! Un email de confirmation vous a été envoyé.")
                    else:
                        messages.warning(request, f"Commande #{commande.id} enregistrée ! L'email de confirmation n'a pas pu être envoyé.")
                except Exception as e:
                    logger.error(f"Erreur envoi email confirmation: {e}")
                    messages.success(request, f"Commande #{commande.id} enregistrée !")
                
                return redirect('mes_commandes')
                
            except Exception as e:
                logger.error(f"Erreur lors de la création de la commande: {e}")
                messages.error(request, "Une erreur est survenue lors de la création de la commande.")
                return redirect('voir_panier')
    else:
        form = CommandeForm(initial={
            'adresse_livraison': client.adresse,
        })
    
    # Calculer le total pour l'affichage
    total = 0
    for item in panier.values():
        if item['type'] == 'animal':
            total += float(item['prix'])
        else:
            total += float(item['prix']) * item['quantite']
    
    context = {
        'form': form,
        'panier': panier,
        'total': total,
    }
    return render(request, 'boutique/passer_commande.html', context)

def inscription(request):
    """
    Inscription d'un nouvel utilisateur avec email de bienvenue
    """
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            try:
                user = form.save()
                client = Client.objects.create(
                    user=user,
                    nom=request.POST.get('nom'),
                    prenom=request.POST.get('prenom'),
                    email=request.POST.get('email'),
                    telephone=request.POST.get('telephone'),
                    adresse=request.POST.get('adresse'),
                    code_postal=request.POST.get('code_postal'),
                    ville=request.POST.get('ville')
                )
                
                # Connecter l'utilisateur
                login(request, user)
                
                # Envoyer l'email de bienvenue
                try:
                    EmailService.envoyer_bienvenue(client)
                    messages.success(request, "Inscription réussie ! Un email de bienvenue vous a été envoyé.")
                except Exception as e:
                    logger.error(f"Erreur envoi email bienvenue: {e}")
                    messages.success(request, "Inscription réussie !")
                
                return redirect('accueil')
            except Exception as e:
                logger.error(f"Erreur lors de l'inscription: {e}")
                messages.error(request, "Une erreur est survenue lors de l'inscription.")
    else:
        form = UserCreationForm()
    
    return render(request, 'boutique/inscription.html', {'form': form})


#  Formulaire de contact avec envoi d'email

def contact(request):
    
    if request.method == 'POST':
        nom = request.POST.get('nom')
        email = request.POST.get('email')
        sujet = request.POST.get('sujet')
        message = request.POST.get('message')
        
        # Validation basique
        if not all([nom, email, sujet, message]):
            messages.error(request, "Tous les champs sont obligatoires.")
            return render(request, 'boutique/contact.html')
        
        try:
            # Envoyer l'email
            EmailService.envoyer_contact_form(nom, email, sujet, message)
            messages.success(request, "Votre message a été envoyé avec succès ! Nous vous répondrons dans les plus brefs délais.")
            return redirect('contact')
        except Exception as e:
            logger.error(f"Erreur envoi formulaire contact: {e}")
            messages.error(request, "Une erreur est survenue lors de l'envoi du message. Veuillez réessayer plus tard.")
    
    return render(request, 'boutique/contact.html')
    


# boutique/views.py - Mise à jour de la fonction ajouter_au_panier

def ajouter_au_panier(request, type_produit, id_produit):
    """
    Ajoute un article au panier et affiche une page de confirmation
    """
    panier = request.session.get('panier', {})
    item_info = None
    suggestions = []
    
    if type_produit == 'animal':
        animal = get_object_or_404(Animal, id=id_produit)
        if animal.statut == 'disponible':
            key = f'animal_{id_produit}'
            panier[key] = {
                'type': 'animal',
                'id': id_produit,
                'nom': animal.nom,
                'prix': str(animal.prix),
                'quantite': 1,
            }
            item_info = {
                'type': 'animal',
                'nom': animal.nom,
                'prix': animal.prix,
                'objet': animal,
                'quantite': 1,
            }
            
            # Suggestions d'animaux similaires
            suggestions = Animal.objects.filter(
                categorie=animal.categorie,
                statut='disponible'
            ).exclude(id=animal.id)[:4]
            # Convertir en format pour le template
            suggestions = [{'type': 'animal', **s.__dict__} for s in suggestions]
            
            messages.success(request, f"{animal.nom} a été ajouté au panier")
    
    elif type_produit == 'produit':
        produit = get_object_or_404(Produit, id=id_produit)
        quantite = int(request.GET.get('quantite', 1))
        
        if produit.disponible and produit.stock >= quantite:
            key = f'produit_{id_produit}'
            if key in panier:
                nouvelle_quantite = min(panier[key]['quantite'] + quantite, produit.stock)
                panier[key]['quantite'] = nouvelle_quantite
                quantite_ajoutee = nouvelle_quantite
            else:
                panier[key] = {
                    'type': 'produit',
                    'id': id_produit,
                    'nom': produit.nom,
                    'prix': str(produit.prix_unitaire),
                    'quantite': quantite,
                }
                quantite_ajoutee = quantite
            
            item_info = {
                'type': 'produit',
                'nom': produit.nom,
                'prix': produit.prix_unitaire,
                'objet': produit,
                'quantite': quantite_ajoutee,
            }
            
            # Suggestions de produits similaires
            suggestions = Produit.objects.filter(
                categorie=produit.categorie,
                disponible=True
            ).exclude(id=produit.id)[:4]
            # Convertir en format pour le template
            suggestions = [{'type': 'produit', **s.__dict__} for s in suggestions]
            
            messages.success(request, f"{produit.nom} a été ajouté au panier")
    
    # Sauvegarder le panier
    request.session['panier'] = panier
    
    # Calculer le total et le nombre d'articles pour l'affichage
    total_panier = 0
    total_articles = 0
    panier_recap = {}
    
    for key, item in panier.items():

        item_copy = item.copy()           
        if item['type'] == 'animal':
            try:
                animal = Animal.objects.get(id=item['id'])
                item_copy['objet'] = animal
                panier_recap[key] = item_copy
                total_panier += float(animal.prix)
                total_articles += 1
            except Animal.DoesNotExist:
                continue
        else:
            try:
                produit = Produit.objects.get(id=item['id'])
                item_copy['objet'] = produit
                panier_recap[key] = item_copy
                total_panier += float(produit.prix_unitaire) * item['quantite']
                total_articles += item['quantite']
            except Produit.DoesNotExist:
                continue
    
    context = {
        'item': item_info,
        'suggestions': suggestions,
        'panier_recap': panier_recap,
        'total_panier': total_panier,
        'total_articles': total_articles,
    }
    return render(request,'boutique/mes_commandes.html',context)
    #return render(request, 'boutique/ajouter_au_panier.html', context)
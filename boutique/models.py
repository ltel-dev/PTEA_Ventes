from django.db import models

# boutique/forms.py

# boutique/models.py
from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone

class Categorie(models.Model):
    nom = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    image = models.ImageField(upload_to='categories/', blank=True, null=True)
    date_creation = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name_plural = "Catégories"
    
    def __str__(self):
        return self.nom

class Animal(models.Model):
    SEXE_CHOICES = [
        ('M', 'Mâle'),
        ('F', 'Femelle'),
    ]
    
    STATUT_CHOICES = [
        ('disponible', 'Disponible'),
        ('vendu', 'Vendu'),
        ('reserve', 'Réservé'),
    ]
    
    nom = models.CharField(max_length=100)
    categorie = models.ForeignKey(Categorie, on_delete=models.CASCADE, related_name='animaux')
    race = models.CharField(max_length=100)
    age = models.IntegerField(help_text="Âge en mois")
    poids = models.DecimalField(max_digits=5, decimal_places=2, help_text="Poids en kg")
    sexe = models.CharField(max_length=1, choices=SEXE_CHOICES)
    description = models.TextField()
    prix = models.DecimalField(max_digits=10, decimal_places=2)
    image_principale = models.ImageField(upload_to='animaux/', null=True, blank=True)
    statut = models.CharField(max_length=20, choices=STATUT_CHOICES, default='disponible')
    date_ajout = models.DateTimeField(auto_now_add=True)
    disponible_depuis = models.DateField(default=timezone.now)
    
    def __str__(self):
        return f"{self.nom} - {self.race}"

class Produit(models.Model):
    UNITE_CHOICES = [
        ('kg', 'Kilogramme'),
        ('L', 'Litre'),
        ('piece', 'Pièce'),
        ('douzaine', 'Douzaine'),
    ]
    
    nom = models.CharField(max_length=200)
    categorie = models.ForeignKey(Categorie, on_delete=models.CASCADE, related_name='produits')
    description = models.TextField()
    prix_unitaire = models.DecimalField(max_digits=10, decimal_places=2)
    unite = models.CharField(max_length=20, choices=UNITE_CHOICES, default='piece')
    stock = models.IntegerField(default=0)
    image = models.ImageField(upload_to='produits/', null=True, blank=True)
    date_ajout = models.DateTimeField(auto_now_add=True)
    date_expiration = models.DateField(null=True, blank=True)
    disponible = models.BooleanField(default=True)
    
    def __str__(self):
        return self.nom

class ImageAnimal(models.Model):
    animal = models.ForeignKey(Animal, on_delete=models.CASCADE, related_name='images')
    image = models.ImageField(upload_to='animaux/galerie/')
    legende = models.CharField(max_length=200, blank=True)
    
    def __str__(self):
       # return f"Image de {self.animal.nom}"
        return f"{self.image} - {self.legende}"
class Client(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, null=True, blank=True)
    nom = models.CharField(max_length=100)
    prenom = models.CharField(max_length=100)
    email = models.EmailField(unique=True)
    telephone = models.CharField(max_length=20)
    adresse = models.TextField()
    code_postal = models.CharField(max_length=10)
    ville = models.CharField(max_length=100)
    date_inscription = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.prenom} {self.nom}"

class Commande(models.Model):
    STATUT_CHOICES = [
        ('en_attente', 'En attente'),
        ('confirmee', 'Confirmée'),
        ('preparation', 'En préparation'),
        ('expediee', 'Expédiée'),
        ('livree', 'Livrée'),
        ('annulee', 'Annulée'),
    ]
    
    client = models.ForeignKey(Client, on_delete=models.CASCADE, related_name='commandes')
    date_commande = models.DateTimeField(auto_now_add=True)
    statut = models.CharField(max_length=20, choices=STATUT_CHOICES, default='en_attente')
    montant_total = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    adresse_livraison = models.TextField()
    notes = models.TextField(blank=True)
    date_livraison_souhaitee = models.DateField(null=True, blank=True)
    
    def __str__(self):
        return f"Commande {self.id} - {self.client.nom}"

class LigneCommande(models.Model):
    TYPE_PRODUIT_CHOICES = [
        ('animal', 'Animal'),
        ('produit', 'Produit'),
    ]
    
    commande = models.ForeignKey(Commande, on_delete=models.CASCADE, related_name='lignes')
    type_produit = models.CharField(max_length=10, choices=TYPE_PRODUIT_CHOICES)
    animal = models.ForeignKey(Animal, on_delete=models.SET_NULL, null=True, blank=True)
    produit = models.ForeignKey(Produit, on_delete=models.SET_NULL, null=True, blank=True)
    quantite = models.IntegerField(default=1)
    prix_unitaire = models.DecimalField(max_digits=10, decimal_places=2)
    
    def __str__(self):
        if self.animal:
            return f"{self.animal.nom} - Quantité: {self.quantite}"
        return f"{self.produit.nom} - Quantité: {self.quantite}"

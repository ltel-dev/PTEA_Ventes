from django.contrib import admin

# boutique/admin.py
from django.contrib import admin
from .models import Categorie, Animal, Produit, ImageAnimal, Client, Commande, LigneCommande

class ImageAnimalInline(admin.TabularInline):
    model = ImageAnimal
    extra = 3

@admin.register(Categorie)
class CategorieAdmin(admin.ModelAdmin):
    list_display = ['nom', 'date_creation']
    search_fields = ['nom']

@admin.register(Animal)
class AnimalAdmin(admin.ModelAdmin):
    list_display = ['nom', 'race', 'categorie', 'prix', 'statut']
    list_filter = ['categorie', 'statut', 'sexe']
    search_fields = ['nom', 'race', 'description']
    inlines = [ImageAnimalInline]

@admin.register(Produit)
class ProduitAdmin(admin.ModelAdmin):
    list_display = ['nom', 'categorie', 'prix_unitaire', 'stock', 'disponible']
    list_filter = ['categorie', 'disponible']
    search_fields = ['nom', 'description']

@admin.register(Client)
class ClientAdmin(admin.ModelAdmin):
    list_display = ['nom', 'prenom', 'email', 'telephone', 'ville']
    search_fields = ['nom', 'prenom', 'email']

class LigneCommandeInline(admin.TabularInline):
    model = LigneCommande
    extra = 1

@admin.register(Commande)
class CommandeAdmin(admin.ModelAdmin):
    list_display = ['id', 'client', 'date_commande', 'statut', 'montant_total']
    list_filter = ['statut', 'date_commande']
    search_fields = ['client__nom', 'client__email']
    inlines = [LigneCommandeInline]

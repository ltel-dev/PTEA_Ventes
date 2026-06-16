
# boutique/urls.py
from django.urls import path
from . import views
from django.contrib.auth import views as auth_views

""" app_name = 'ventes', 'accueil', """

urlpatterns = [
    path('', views.accueil, name='accueil'),
    path('animaux/', views.liste_animaux, name='liste_animaux'),
    path('animal/<int:animal_id>/', views.detail_animal, name='detail_animal'),
    path('produits/', views.liste_produits, name='liste_produits'),
    path('produit/<int:produit_id>/', views.detail_produit, name='detail_produit'),
    path('panier/', views.voir_panier, name='voir_panier'),
    path('panier/ajouter/<str:type_produit>/<int:id_produit>/', views.ajouter_au_panier, name='ajouter_au_panier'),
        
    path('commande/', views.passer_commande, name='passer_commande'),
    path('mes_commandes/', views.mes_commandes, name='mes_commandes'),
    path('inscription/', views.inscription, name='inscription'),
    path('contact/', views.contact, name='contact'),

    path('panier/supprimer/<str:key>/', views.supprimer_du_panier, name='supprimer_du_panier'),
    path('panier/supprimer-confirme/<str:key>/', views.supprimer_du_panier_confirme, name='supprimer_du_panier_confirme'),
    path('panier/vider/', views.vider_panier, name='vider_panier'),
    path('panier/mise-a-jour/<str:key>/', views.mettre_a_jour_quantite, name='mettre_a_jour_quantite'),

    path('login/', auth_views.LoginView.as_view(template_name='registration/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(next_page='accueil'), name='logout'),
    path('password-reset/', auth_views.PasswordResetView.as_view(), name='password_reset'),
    path('password-reset/done/', auth_views.PasswordResetDoneView.as_view(), name='password_reset_done'),
    path('reset/<uidb64>/<token>/', auth_views.PasswordResetConfirmView.as_view(), name='password_reset_confirm'),
    path('reset/done/', auth_views.PasswordResetCompleteView.as_view(), name='password_reset_complete'),
   
]


import xarray as xr
import copernicusmarine
import matplotlib.pyplot as plt
import numpy as np
import cartopy.crs as ccrs
import cartopy.feature as cfeature
import os

# =============================================================================
# 1. CONFIGURATION GÉNÉRALE ET CHEMINS
# =============================================================================
dossier_travail = "C:/Users/33782/Documents/MARE/datasets"
dossier_sortie_principal = "C:/Users/33782/Documents/MARE/Cartes_Annuelles_Chl"
os.makedirs(dossier_sortie_principal, exist_ok=True)

annee_debut = 2000
annee_fin = 2024

# Zone géographique (Portugal)
lat_min, lat_max = 36.0, 44.5
lon_min, lon_max = -12.0, -8.0

profondeurs = ["0_494","MLD","250","400","600"]
seasons = ["Winter", "Spring", "Summer", "Fall"]

# =============================================================================
# 🎛️ TABLEAU DE BORD : TES BORNES MANUELLES PAR PROFONDEUR
# Remplis ici à la main tes extrêmes pour chaque profondeur (communs à l'année)
# Note : J'ai mis 3 décimales car la chlorophylle chute très vite en profondeur.
# =============================================================================
bornes_chl = {
    "0_494": (0.010, 1.3),  # Échelle surface (forte concentration)
    "MLD":   (0.050, 1.3),  # Échelle à la MLD
    "250":   (0.007, 0.035),  # Échelle 250m (très faible)
    "400":   (0.005, 0.025),  # Échelle 400m
    "600":   (0.006, 0.025)   # Échelle 600m
}

# Palette demandée : Rainbow pure
cmap_chl = plt.cm.rainbow.copy()

# =============================================================================
# 2. CHARGEMENT DE LA BATHYMÉTRIE
# =============================================================================
print("Connexion à Copernicus Marine (Bathymétrie)...")
DATASET_id_bathy = "cmems_mod_ibi_phy_my_0.027deg-3D_static"
try:
    ds_bathy = copernicusmarine.open_dataset(dataset_id=DATASET_id_bathy)
    ds_b = ds_bathy.sel(latitude=slice(lat_min, lat_max), longitude=slice(lon_min, lon_max))
    bathy = ds_b['deptho'].load()
    toutes_les_isobathes = [200, 300, 400, 500, 600, 700, 800, 900, 1000]
    isobathes_avec_texte = [200, 400, 600, 1000]
except Exception as e:
    print(f"⚠️ Erreur bathymétrie : {e}. Contour ignoré.")
    bathy = None

# =============================================================================
# 3. BOUCLE DE CARTOGRAPHIE (PROFONDEUR -> SAISON -> ANNÉE)
# =============================================================================
print("\n=== DÉBUT DE LA GÉNÉRATION DES CARTES DE CHLOROPHYLLE ===")

for prof in profondeurs:
    print(f"\n🚀 Ouverture du dataset pour la profondeur : {prof}...")
    
    # Création du sous-dossier spécifique pour ranger cette profondeur
    dossier_prof = os.path.join(dossier_sortie_principal, prof)
    os.makedirs(dossier_prof, exist_ok=True)
    
    nom_fichier_data = os.path.join(dossier_travail, f"moyennes_chl_{prof}_{annee_debut}_{annee_fin}.nc")
    
    if not os.path.exists(nom_fichier_data):
        print(f"⚠️ Fichier introuvable pour {prof}. Exécute d'abord le script de génération de dataset.")
        continue
        
    ds_chl = xr.open_dataset(nom_fichier_data)
    
    # Sécurité sur le nom de la variable (mean_chl ou chl)
    var_name = 'mean_chl' if 'mean_chl' in ds_chl.variables else 'chl'
    
    # Récupération de tes bornes manuelles pour cette profondeur
    vmin_manuel, vmax_manuel = bornes_chl[prof]
    
    for season in seasons:
        label_saison = {"Winter": "DJF", "Spring": "MAM", "Summer": "JJA", "Fall": "SON"}[season]
        
        for year in range(annee_debut, annee_fin + 1):
            try:
                map_data = ds_chl[var_name].sel(season=season, year=year).load()
            except KeyError:
                continue

            # --- TRACÉ DE LA FIGURE ---
            projection_cartopy = ccrs.PlateCarree()
            fig, ax = plt.subplots(figsize=(10, 8), subplot_kw={'projection': projection_cartopy})
            ax.set_extent([lon_min, lon_max, lat_min, lat_max], crs=projection_cartopy)
            
            # Habillage cartographique
            ax.set_facecolor('#EAECEE')
            ax.add_feature(cfeature.LAND.with_scale('10m'), facecolor='#D5D8DC', zorder=3)
            ax.add_feature(cfeature.COASTLINE.with_scale('10m'), edgecolor='black', linewidth=1.0, zorder=5)
            ax.add_feature(cfeature.BORDERS.with_scale('10m'), linestyle=':', edgecolor='gray', zorder=5)
            
            # Fond coloré biologique
            im = ax.pcolormesh(
                map_data.longitude, map_data.latitude, map_data.values, 
                cmap=cmap_chl, vmin=vmin_manuel, vmax=vmax_manuel, 
                shading='auto', transform=projection_cartopy, zorder=1
            )
            
            # Isobathes de bathymétrie
            if bathy is not None:
                ax.contour(bathy.longitude, bathy.latitude, bathy.values, levels=toutes_les_isobathes, colors='#34495E', linewidths=0.5, alpha=0.6, transform=projection_cartopy, zorder=2)
                lignes_cles = ax.contour(bathy.longitude, bathy.latitude, bathy.values, levels=isobathes_avec_texte, colors='black', linewidths=0.8, transform=projection_cartopy, zorder=2)
                textes = ax.clabel(lignes_cles, inline=True, fmt='%d m', fontsize=8, colors='black')
                for txt in textes: txt.set_weight('bold')
            
            # Grilles de coordonnées
            gl = ax.gridlines(draw_labels=True, linestyle=':', alpha=0.5, color='gray', zorder=6)
            gl.top_labels = False; gl.right_labels = False
            gl.xlabel_style = {'size': 9}
            gl.ylabel_style = {'size': 9}
            
            # Titre dynamique complet
            titre_prof = "Mixed Layer Depth (MLD)" if prof == "MLD" else f"{prof}m" if prof != "0_494" else "Surface (0.494m)"
            titre_complet = f"Chlorophyll-a : {season} ({label_saison}) {year}\nat {titre_prof}"
            ax.set_title(titre_complet, fontsize=12, weight='bold', pad=15)
            
            # ---------------------------------------------------------------------
            # 🎯 FORÇAGE DES EXTRÊMES SUR LA COLORBAR
            # ---------------------------------------------------------------------
            # 1. On calcule 7 paliers exactes
            ticks_forcees = np.linspace(vmin_manuel, vmax_manuel, 7)
            
            # 2. Initialisation de la barre
            cbar = fig.colorbar(im, ax=ax, pad=0.03, shrink=0.8, orientation='vertical', ticks=ticks_forcees)
            
            # 3. VERROU TEXTUEL : On force l'écriture avec 3 décimales pour capter les petites valeurs de fond
            cbar.ax.set_yticklabels([f"{val:.3f}" for val in ticks_forcees])
            
            # 4. EXTRÊMES EN GRAS : On applique le style 'bold' au premier et dernier label
            labels_colorbar = cbar.ax.get_yticklabels()
            labels_colorbar[0].set_weight('bold')   # VMIN
            labels_colorbar[-1].set_weight('bold')  # VMAX
            
            cbar.set_label('Chlorophyll-a concentration ($mg/m^3$)', fontsize=10, weight='bold', labelpad=10)
            
            plt.tight_layout()
            
            # Sauvegarde structurée par profondeur
            nom_sortie = os.path.join(dossier_prof, f"Chl_{prof}_{season}_{year}.png")
            plt.savefig(nom_sortie, dpi=300, bbox_inches='tight')
            
            # Nettoyage RAM immédiat
            plt.close(fig)
            
        print(f"   -> Cartes {season} générées de {annee_debut} à {annee_fin}.")

    ds_chl.close()

print("\n" + "="*70 + "\n✅ SUCCÈS : Vos 500 cartes de chlorophylle ont été classées avec succès !")

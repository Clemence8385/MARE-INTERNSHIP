import xarray as xr
import copernicusmarine
import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm
import numpy as np
import cartopy.crs as ccrs
import cartopy.feature as cfeature
import os

# ===============================================================================
# 1. GENERAL CONFIGURATION AND PATHS
# ===============================================================================
dossier_travail = "C:/Users/33782/Documents/MARE/datasets"
dossier_sortie_principal = "C:/Users/33782/Documents/MARE/Cartes_Annuelles_Courants"
os.makedirs(dossier_sortie_principal, exist_ok=True)

annee_debut = 2000
annee_fin = 2024

# Geographic area
lat_min, lat_max = 36.0, 44.5
lon_min, lon_max = -12.0, -8.0

profondeurs = ["0_494", "250", "MLD", "400", "600"]
seasons = ["Winter", "Spring", "Summer", "Fall"]

# ===============================================================================
# 🎛️ DASHBOARD: MANUAL SYMMETRICAL LIMITS
# Indicates only the absolute maximum value.

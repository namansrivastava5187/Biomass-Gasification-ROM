import pandas as pd

def calculate_standard_dry_volatiles(biomass_name, moisture, ash, fixed_carbon, ult_c, ult_h, ult_o, lhv_biomass):
    \"\"\"
    Calculates the empirical chemical formula and Enthalpy of Formation (Hf) 
    of the pure Dry Volatile Matter, isolating it from moisture and fixed carbon.
    \"\"\"
    # --- 1. MASS BREAKDOWN (100g AR Basis) ---
    m_sample = 100.0
    m_moisture = m_sample * (moisture / 100.0)
    m_ash = m_sample * (ash / 100.0)
    m_fc = m_sample * (fixed_carbon / 100.0)
    m_daf = m_sample - m_moisture - m_ash
    
    # --- 2. ELEMENTAL POOLING (Isolating Dry Volatiles) ---
    total_c = m_daf * (ult_c / 100.0)
    total_h = m_daf * (ult_h / 100.0)
    total_o = m_daf * (ult_o / 100.0)
    
    # Subtract fixed carbon from total carbon. 
    # Moisture is ignored entirely, isolating the pure dry volatiles.
    vol_c = total_c - m_fc
    vol_h = total_h
    vol_o = total_o
    
    # --- 3. EMPIRICAL FORMULA (Normalized to C=1) ---
    moles_c = vol_c / 12.011
    moles_h = vol_h / 1.008
    moles_o = vol_o / 15.999
    
    x = moles_h / moles_c  # Hydrogen ratio
    y = moles_o / moles_c  # Oxygen ratio
    
    formula_string = f"C 1.0 H {x:.2f} O {y:.2f}"
    mw_volatiles = 12.011 + (x * 1.008) + (y * 15.999)
    
    # --- 4. THERMODYNAMIC ENERGY BALANCE ---
    lhv_carbon = 32.0 # kJ/g
    heat_loss_factor = 0.95 # 5% heat loss assumed in thesis setup
    
    # Heat released by dry volatiles = (Total AR Heat) - (Heat from FC)
    e_volatiles_kj = ((lhv_biomass * m_sample) - (lhv_carbon * m_fc)) * heat_loss_factor
    
    # Molar heat of combustion (exothermic = negative)
    delta_hc = -(e_volatiles_kj / moles_c)
    
    # --- 5. HESS'S LAW ---
    # Reaction: C_1 H_x O_y + zO2 -> 1 CO2 + (x/2) H2O(g)
    hf_co2 = -393.5 # kJ/mol
    hf_h2o_g = -285.8 # kJ/mol (Gas phase required for LHV)
    
    hf_products = (1.0 * hf_co2) + ((x / 2.0) * hf_h2o_g)  
    delta_hf_volatiles = hf_products - delta_hc
    
    # Convert kJ/mol to cal/g for RocketCEA
    hf_cal_per_g = (delta_hf_volatiles * 239.006) / mw_volatiles
    
    return {
        "Biomass": biomass_name,
        "Dry Volatile Formula": formula_string,
        "MW (g/mol)": round(mw_volatiles, 2),
        "Hc (kJ/mol)": round(delta_hc, 2),
        "Hf (kJ/mol)": round(delta_hf_volatiles, 2),
        "RocketCEA Hf (cal/g)": round(hf_cal_per_g, 2)
    }

# --- THESIS BIOMASS DATA ---
biomass_data = [
    ("Agro-Residue Pellets", 10.5, 10, 13.5, 45.7, 6.61, 46.12, 15.0),
    ("Wood Pellets", 7.5, 4.0, 13.5, 49.6, 6.5, 43.4, 16.0),
    ("Coconut Shells", 10.0, 1.3, 17.7, 52.7, 6.03, 41.2, 18.0)
]

# --- EXECUTE ---
results = [calculate_standard_dry_volatiles(*data) for data in biomass_data]
df_results = pd.DataFrame(results)
print(df_results.to_string(index=False))

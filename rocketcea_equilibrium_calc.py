import re
import pandas as pd
from rocketcea.cea_obj import CEA_Obj, add_new_fuel, add_new_oxidizer

# 1. Register the Biomass Fuels
fuels_data = {
    'Wood_Pellets': {'formula': 'C 1 H 2.26 O 0.95', 'h_kj_mol': -277.29},
    'Agro_Residue': {'formula': 'C 1 H 2.74 O 1.21', 'h_kj_mol': -251.66},
    'Coconut_Shells': {'formula': 'C 1 H 2.19 O 0.94', 'h_kj_mol': -222.43}
}

for fuel_name, props in fuels_data.items():
    fuel_card = f'''
    fuel {fuel_name} {props['formula']} wt%=100
    h,kj/mol={props['h_kj_mol']} t(k)=298.15
    '''
    try:
        add_new_fuel(fuel_name, fuel_card)
    except ValueError:
        pass

# 2. Dynamic Oxidizer Parser
def parse_oxidizer_atomic(ox_string):
    ox_string_clean = ox_string.strip().lower()
    
    if ox_string_clean == 'air':
        ox_name = "Air_Atomic"
        ox_card = "oxid Air_Atomic O 42.0 N 158.0 \n h,kj/mol=0.0 t(k)=298.15"
        try: add_new_oxidizer(ox_name, ox_card)
        except ValueError: pass
        return ox_name

    match = re.match(r'(\d+(?:\.\d+)?)%\s*o2\s*-\s*(\d+(?:\.\d+)?)%\s*(co2|steam|n2)', ox_string_clean)
    if match:
        pct_o2 = float(match.group(1))
        pct_other = float(match.group(2))
        other_gas = match.group(3)

        ox_name = f"OX_{pct_o2:.0f}_{other_gas}"

        if other_gas == 'co2':
            h_kj_mol = (pct_other / 100.0) * -393.52
            o_atoms = 2 * pct_o2 + 2 * pct_other
            c_atoms = pct_other
            ox_card = f"oxid {ox_name} O {o_atoms} C {c_atoms} \n h,kj/mol={h_kj_mol} t(k)=298.15"
        elif other_gas == 'steam':
            h_kj_mol = (pct_other / 100.0) * -241.82
            o_atoms = 2 * pct_o2 + pct_other
            h_atoms = 2 * pct_other
            ox_card = f"oxid {ox_name} O {o_atoms} H {h_atoms} \n h,kj/mol={h_kj_mol} t(k)=298.15"
        elif other_gas == 'n2':
            h_kj_mol = 0.0
            o_atoms = 2 * pct_o2
            n_atoms = 2 * pct_other
            ox_card = f"oxid {ox_name} O {o_atoms} N {n_atoms} \n h,kj/mol={h_kj_mol} t(k)=298.15"

        try:
            add_new_oxidizer(ox_name, ox_card)
        except ValueError:
            pass
        return ox_name

    raise ValueError(f"Could not parse oxidizer: {ox_string}")

# 3. Text Parser
def parse_cea_composition(cea_output_string):
    lines = cea_output_string.split('\n')
    parsing_fractions = False
    composition = {}
    
    for line in lines:
        if "MOLE FRACTIONS" in line:
            parsing_fractions = True
            continue
            
        if parsing_fractions:
            if "THERMODYNAMIC PROPERTIES" in line or "* THERMODYNAMIC PROPERTIES" in line:
                break
            
            match = re.match(r'\s*\*?([A-Za-z0-9]+)\s+([0-9\.]+)', line)
            if match:
                species = match.group(1)
                chamber_fraction = float(match.group(2))
                if chamber_fraction > 0.00001: 
                    composition[species] = round(chamber_fraction * 100.0, 3)
                
    return composition

# 4. Main wrapper
def run_cea_simulation(fuel_name, ox_string, phi_v):
    ox_name = parse_oxidizer_atomic(ox_string)
    C = CEA_Obj(oxName=ox_name, fuelName=fuel_name)
    
    mr_val = C.getMRforER(ERphi=phi_v)
    
    T_R = C.get_Temperatures(Pc=14.7, MR=mr_val)[0]
    T_K = round(T_R * (5.0 / 9.0), 1)
    
    raw_output = C.get_full_cea_output(Pc=14.7, MR=mr_val, eps=40.0, short_output=1)
    comp_dict = parse_cea_composition(raw_output)
    
    return {
        'Fuel': fuel_name.replace('_', ' '),
        'Oxidizer': ox_string,
        'Phi_v': phi_v,
        'Tpb (K)': T_K,
        'CO (%)': comp_dict.get('CO', 0.0),
        'H2 (%)': comp_dict.get('H2', 0.0),
        'CH4 (%)': comp_dict.get('CH4', 0.0),
        'CO2 (%)': comp_dict.get('CO2', 0.0),
        'N2 (%)': comp_dict.get('N2', 0.0)
    }

# 5. Execution
if __name__ == "__main__":
    test_cases = [
        # Wood Pellets
        ('Wood_Pellets', 'Air', 2.6),
        ('Wood_Pellets', 'Air', 2.35),
        ('Wood_Pellets', 'Air', 1.56),
        ('Wood_Pellets', 'Air', 1.1),
        ('Wood_Pellets', '23% O2 - 77% CO2', 1.72),
        ('Wood_Pellets', '23% O2 - 77% CO2', 1.04),
        ('Wood_Pellets', '23% O2 - 77% Steam', 2.11),
        ('Wood_Pellets', '23% O2 - 77% Steam', 1.54),
        ('Wood_Pellets', '23% O2 - 77% Steam', 1.04),
        ('Wood_Pellets', '23% O2 - 77% Steam', 0.87),
        ('Wood_Pellets', '30% O2 - 70% Steam', 2.04),
        ('Wood_Pellets', '30% O2 - 70% Steam', 1.42),
        ('Wood_Pellets', '30% O2 - 70% Steam', 0.94),
        ('Wood_Pellets', '40% O2 - 60% Steam', 1.95),
        ('Wood_Pellets', '40% O2 - 60% Steam', 1.35),
        ('Wood_Pellets', '40% O2 - 60% Steam', 0.94),

        # Agro-Residue
        ('Agro_Residue', 'Air', 2.38),
        ('Agro_Residue', 'Air', 2.0),
        ('Agro_Residue', 'Air', 1.68),
        ('Agro_Residue', 'Air', 1.2),
        ('Agro_Residue', '28% O2 - 72% N2', 2.7),
        ('Agro_Residue', '28% O2 - 72% N2', 1.96),
        ('Agro_Residue', '28% O2 - 72% N2', 1.68),
        ('Agro_Residue', '28% O2 - 72% N2', 1.34),
        ('Agro_Residue', '33% O2 - 67% N2', 3.1),
        ('Agro_Residue', '33% O2 - 67% N2', 1.8),
        ('Agro_Residue', '33% O2 - 67% N2', 1.5),
        ('Agro_Residue', '43% O2 - 57% N2', 3.86),
        ('Agro_Residue', '43% O2 - 57% N2', 2.7),
        ('Agro_Residue', '43% O2 - 57% N2', 2.3),
        ('Agro_Residue', '19% O2 - 81% CO2', 2.18),
        ('Agro_Residue', '19% O2 - 81% CO2', 1.67),
        ('Agro_Residue', '19% O2 - 81% CO2', 1.15),
        ('Agro_Residue', '19% O2 - 81% CO2', 0.79),
        ('Agro_Residue', '23% O2 - 77% CO2', 2.19),
        ('Agro_Residue', '23% O2 - 77% CO2', 1.79),
        ('Agro_Residue', '23% O2 - 77% CO2', 1.68),
        ('Agro_Residue', '23% O2 - 77% CO2', 0.96),
        ('Agro_Residue', '23% O2 - 77% CO2', 0.55),
        ('Agro_Residue', '32% O2 - 68% CO2', 2.69),
        ('Agro_Residue', '32% O2 - 68% CO2', 2.37),
        ('Agro_Residue', '32% O2 - 68% CO2', 2.03),
        ('Agro_Residue', '32% O2 - 68% CO2', 1.11),
        ('Agro_Residue', '42% O2 - 58% CO2', 3.1),
        ('Agro_Residue', '42% O2 - 58% CO2', 2.7),
        ('Agro_Residue', '42% O2 - 58% CO2', 2.04),
        ('Agro_Residue', '42% O2 - 58% CO2', 1.64),
        ('Agro_Residue', '42% O2 - 58% CO2', 1.02),
        ('Agro_Residue', '40% O2 - 60% Steam', 1.2),
        ('Agro_Residue', '40% O2 - 60% Steam', 1.05),

        # Coconut Shells
        ('Coconut_Shells', 'Air', 3.3),
        ('Coconut_Shells', 'Air', 2.44),
        ('Coconut_Shells', 'Air', 1.88),
        ('Coconut_Shells', 'Air', 1.54),
        ('Coconut_Shells', 'Air', 1.22),
        ('Coconut_Shells', 'Air', 1.03),
        ('Coconut_Shells', '19% O2 - 81% CO2', 2.67),
        ('Coconut_Shells', '19% O2 - 81% CO2', 1.98),
        ('Coconut_Shells', '19% O2 - 81% CO2', 1.58),
        ('Coconut_Shells', '19% O2 - 81% CO2', 1.24),
        ('Coconut_Shells', '19% O2 - 81% CO2', 0.79),
        ('Coconut_Shells', '23% O2 - 77% CO2', 3.25),
        ('Coconut_Shells', '23% O2 - 77% CO2', 2.4),
        ('Coconut_Shells', '23% O2 - 77% CO2', 1.7),
        ('Coconut_Shells', '23% O2 - 77% CO2', 1.25),
        ('Coconut_Shells', '23% O2 - 77% CO2', 0.92),
        ('Coconut_Shells', '32% O2 - 68% CO2', 3.7),
        ('Coconut_Shells', '32% O2 - 68% CO2', 2.67),
        ('Coconut_Shells', '32% O2 - 68% CO2', 2.17),
        ('Coconut_Shells', '32% O2 - 68% CO2', 1.42)
    ]

    results = []
    for fuel, ox, phi in test_cases:
        try:
            res = run_cea_simulation(fuel, ox, phi)
            results.append(res)
        except Exception as e:
            print(f"Failed on {fuel} | {ox} | phi={phi} -> {e}")
            
    df_results = pd.DataFrame(results)
    
    pd.set_option('display.max_columns', None)
    pd.set_option('display.width', 1000)
    
    print(df_results.to_string(index=False))
    df_results.to_csv('cea_results.csv', index=False)

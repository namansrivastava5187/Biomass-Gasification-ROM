# Physics-Guided Reduced-Order Model for Biomass Gasification Syngas Prediction

This repository contains the computational tools and datasets used to develop a physics-guided reduced-order model (ROM) for predicting syngas composition from a biomass gasifier. The model combines NASA-CEA thermodynamic equilibrium calculations with an Artificial Neural Network (ANN) to improve the prediction of kinetically limited species, particularly carbon monoxide (CO).

## Repository Contents

* `calculate_standard_dry_volatiles.py`: A Python script that calculates the empirical chemical formula and Enthalpy of Formation (Hf) of pure dry volatile matter from solid biomass. It isolates the volatiles from moisture and fixed carbon to prepare accurate inputs for thermodynamic modeling.
* `rocketcea_equilibrium_calc.py`: A batch-calculation script that integrates with NASA-CEA (via the `rocketcea` wrapper) to generate baseline thermodynamic equilibrium mole fractions (CO, H₂, CH₄, CO₂, N₂) across 70 experimental conditions spanning different biomass fuels and oxidizer blends.
* `gasification_ROM_notebook.ipynb`: The primary machine-learning pipeline Jupyter Notebook. It handles feature engineering, ANN training, cross-validation, and sensitivity analysis. *(Note: Please ensure you upload your local copy of the Jupyter notebook to the repository alongside these files).*

## Dependencies

To run the code in this repository, you will need the following Python libraries:
* `pandas`
* `numpy`
* `scikit-learn`
* `rocketcea`
* `matplotlib`

## Usage
1. Run `calculate_standard_dry_volatiles.py` to derive the fuel properties for the gasification runs.
2. Run `rocketcea_equilibrium_calc.py` to generate the equilibrium baseline data (`cea_results.csv`). Note: Requires a local installation of `rocketcea` and NASA-CEA thermodynamic databases.
3. Open and run `gasification_ROM_notebook.ipynb` to train the physics-informed neural network models.

## License
Open-source for academic and research purposes.

# src/pvctools/parasystole/prc.py

# Functions for different phase response curves (PRCs)

import numpy as np





def prc_courtemanche_a(phi, C=0.45, phi_m=0.82, sigma=0.15, S=0.80, N=35, phi_r=0.71):
    """
    Phase response curve equation from Courtemanche et al. (1989).
    Figure 2A-D
    Default parameters are from panel C
    https://www.medicine.mcgill.ca/physio/glasslab/pub_pdf/beyondparasystole_1989.pdf
    """

    # check that phase is between 0 and 1
    assert phi // 1 == 0, f"phi must be between >=0 and <1. Received {phi}"

    return 1 + C*np.exp(-((phi - phi_m) ** 2) / sigma**2) + S*(phi-1)*(phi**N) / (phi**N + phi_r**N)


def prc_courtemanche_e(phi,A=0.35, N1=10, theta1=0.36, S=0.8, N2=40, theta2=0.6):
    """
    Phase response curve equation from Courtemanche et al. (1989).
    Figure 2E
    Default parameters are as in panel E
    https://www.medicine.mcgill.ca/physio/glasslab/pub_pdf/beyondparasystole_1989.pdf
    """

    # check that phase is between 0 and 1
    assert phi // 1 == 0, f"phi must be between >=0 and <1. Received {phi}"


    if phi < 0.6:
        return 1+A*(phi**N1/(phi**N1 + theta1**N1))
    else:
        return 1 + S * (phi - 1) * ((phi**N2) / (phi**N2 + theta2**N2))




def prc_courtemanche_modified(phi, C=0.45, phi_m=0.82, sigma=0.15, S=0.80, N=35, phi_r=0.71):
    """
    Phase response curve equation inspired from Courtemanche et al. (1989).
    https://www.medicine.mcgill.ca/physio/glasslab/pub_pdf/beyondparasystole_1989.pdf

    Default parameters fitted to Khady Diagne's hiPSC experiments.
    """

    # check that phase is between 0 and 1
    assert phi // 1 == 0, f"phi must be between >=0 and <1. Received {phi}"

    if phi < phi_r:
        return 1 + C * np.exp(-((phi - phi_m) ** 2) / sigma**2)
    else:
        return 1 + S * (phi - 1) * ((phi**N) / (phi**N + phi_r**N))



def prc_diagne(phi, p=2.5, m=45, r=0.745, S=0.80, N=35, phi_r=0.71):
    """
    Phase response curve equation derived by Khady Diagne et al. (2025).
    Uses a quotient on the first branch

    Default parameters fitted to Khady Diagne's hiPSC experiments.
    """

    # check that phase is between 0 and 1
    assert phi // 1 == 0, f"phi must be between >=0 and <1. Received {phi}"

    if phi < phi_r:
        return 1 + ((phi-phi_r+0.71)**p) / (m * (r -  (phi-phi_r+0.71)))
    else:
        return 1 + S * (phi - 1) * ((phi**N) / (phi**N + phi_r**N))


def prc_linear(phi, a=0.1, b=0.8, phi_r=0.71):
    """
    Piecewise-linear phase response curve used by Ikeda et al. (1983)
    https://www.sciencedirect.com/science/article/abs/pii/0022519383902977
    """
    # check that phase is between 0 and 1
    assert phi // 1 == 0, f"phi must be between >=0 and <1. Received {phi}"

    if phi < phi_r:
        return a * phi + 1
    else:
        return b * (phi - 1) + 1


def prc_sinusoid(phi, b=0.5):
    """
    Sinusoidal phase response curve. 
    Arnold tongues shown in 
    https://www.nature.com/articles/35065745
    """
    # check that phase is between 0 and 1
    assert phi // 1 == 0, f"phi must be between >=0 and <1. Received {phi}"

    return 1 + b * np.sin(2 * np.pi * phi)


def prc_piecewise_poly(phi, A=60, phi_r=0.71, B=50, S=0.80):
    """
    Piecewise polynomial phase response curve.
    See Desmos for online demonstration:
    https://www.desmos.com/calculator/tbirvmozh9
    
    This function is a piecewise polynomial that is continuous and differentiable
    on the delay and advance regions, with a discontinuity at phi_r.
    
    Default PRC parameters are those fit to experimental data by Khady Diagne (first experiment)
    
    Input: 
        phi: phase (between 0 and 1)
        A: coefficient for the x^4 polynomial in the delay region
        B: coefficient for the x^2 polynomial in the advance region
        S: slope of the linear polynomial in the advance region
        phi_r: phase where discontinuity occurs
    """

    # check that phase is between 0 and 1
    assert phi // 1 == 0, f"phi must be between >=0 and <1. Received {phi}"


    # Auxiliary parameters
    delta_phi_hook = 0.04  # Distance from phi_r to the bottom of the hook
    phi1 = phi_r-0.25 # Point on delay branch where x^4 polynomial begins
    phi2 = phi_r + delta_phi_hook  # Point at the trough of the x^2 polynomial
    
    if B > 0:
        phi3 = S/(2*B) + phi2 # Point where linear term begins
    else:
        phi3 = phi2
        
    c = 1 + S*(phi3-1) - B*(phi3-phi2)**2 # Constant to ensure continuity at phi3

    if 0 <= phi < phi1:
        return 1
    elif phi1 <= phi < phi_r:
        return 1 + A * (phi - phi1)**4
    elif phi_r <= phi < phi3:
        return B*(phi-phi2)**2 + c
    elif phi3 <= phi < 1:
        return 1 + S * (phi - 1)
    else:
        # error
        raise ValueError(f"phi must be between 0 and 1. Received {phi}.")
        

def prc_piecewise_poly_vectorized(phi, A=52, phi_r=0.71, B=25, S=0.8):
    """
    This is prc_piecewise_poly but vectorized for NumPy arrays (good for scipy optmize)
    This runs faster than the original function for large arrays.
    It runs slower for scalar inputs, so use prc_piecewise_poly for scalars.
    """

    # Convert to array and keep track of scalar input
    phi = np.asarray(phi)
    scalar_input = phi.ndim == 0
    phi = phi.reshape(-1)  # ensure it's 1D for indexing

    # Domain check
    if np.any((phi < 0) | (phi >= 1)):
        raise ValueError(f"phi must be in [0, 1). Received values outside this range.")

    # Auxiliary parameters
    delta_phi_hook = 0.04
    phi1 = phi_r - 0.25
    phi2 = phi_r + delta_phi_hook
    phi3 = S / (2 * B) + phi2
    c = 1 + S * (phi3 - 1) - B * (phi3 - phi2)**2

    # Output array
    result = np.empty_like(phi)

    # Region masks
    mask1 = (phi >= 0) & (phi < phi1)
    mask2 = (phi >= phi1) & (phi < phi_r)
    mask3 = (phi >= phi_r) & (phi < phi3)
    mask4 = (phi >= phi3) & (phi < 1)

    # Evaluate each region
    result[mask1] = 1
    result[mask2] = 1 + A * (phi[mask2] - phi1)**4
    result[mask3] = B * (phi[mask3] - phi2)**2 + c
    result[mask4] = 1 + S * (phi[mask4] - 1)

    # Return scalar if input was scalar
    return result[0] if scalar_input else result        
        

if __name__ == "__main__":
    # Test the functions with some example values
    print(prc_courtemanche_a(0.5))
    print(prc_courtemanche_e(0.5))
    print(prc_courtemanche_modified(0.5))
    print(prc_diagne(0.5))
    print(prc_linear(0.5))
    print(prc_sinusoid(0.5))
    print(prc_piecewise_poly(0.5))  # Example usage of the piecewise polynomial PRC
    
    # make a plot of prc_piecewise_poly
    import matplotlib.pyplot as plt
    phi_vals = np.linspace(0, 1, 1000)
    prc_vals = [prc_piecewise_poly(phi%1) for phi in phi_vals]
    plt.plot(phi_vals, prc_vals)
    plt.show()
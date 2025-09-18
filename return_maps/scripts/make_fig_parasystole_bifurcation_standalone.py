# **************************************************************************** #
#                                                                              #
#                                                         :::      ::::::::    #
#    make_fig_parasystole_bifurcation_standalone        :+:      :+:    :+:    #
#                                                     +:+ +:+         +:+      #
#    By: tbury <tbury>                              +#+  +:+       +#+         #
#                                                 +#+#+#+#+#+   +#+            #
#    Created: 2025/07/26 20:43:15 by tbury             #+#    #+#              #
#    Updated: 2025/07/26 22:02:29 by tbury            ###   ########.fr        #
#                                                                              #
# **************************************************************************** #

#updated 2025-08-01 by kdiagne
"""
Make bifurcation plot for modulated parasystole delay model
Using parameters that best fit the patient record
Publication quality fig.

Make standalone script that runs without dependencies on other scripts.

"""

import numpy as np
import plotly.graph_objects as go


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
        

def map_modpara_delay(
    phi,
    ts=1.0,
    te=2.1,
    theta=0.45,
    tlag=0.4,
    allow_interpolated=True,
    prc_fn=prc_piecewise_poly,
    prc_params=None,
    return_diff=False,
    return_resetting_bool=False,
):
    """
    Function for the difference equation (phase map) phi{i+1} = f(phi_{i})
    for modulated parasystole with delay.

    Taken from Bury et al. 2023, Chaos
    https://pubs.aip.org/aip/cha/article/33/12/123130/2931573/The-inverse-problem-for-cardiac-arrhythmias

    Parameters:
    ----------
    phi: current phase value
    ts: period of sinus pacemaker (s)
    te: period of ectopic pacemaker (s)
    theta: refractory period of heart (s)
    tlag: combined conduction time into and out of the focus (s)
    allow_interpolated: whether to allow for interpolated PVCs. If True, the subsequent sinus beat can be expressed if it lands outside the refractory period of the PVC.
    prc_fn: a callable function for the PRC
    prc_params: dict of parameters for the PRC function.
    return_diff: if True, returns the difference between phi_next and phi before modulo 1 taken (useful for computing rotation number)
    return_resetting_bool: if True, returns a boolean indicating whether resetting occurs (i.e., whether the sinus beat is expressed)

    Returns:
    -------
    phi_next: next phase value after applying the map
    delta_phi: difference between phi_next and phi before modulo 1 taken (if return_diff=True)

    """

    if prc_params is None:
        prc_params = {}

    if allow_interpolated:
        resetting_bound = min(theta / te, (ts - theta) / te)
    else:
        resetting_bound = (ts - theta) / te

    # range where no resetting occurs (sinus blocked)
    if (0 <= phi) and (phi < resetting_bound):
        delta_phi = ts / te

    # range where resetting occurs (sinus expressed)
    elif (resetting_bound <= phi) and (phi < 1):
        delta_phi = ts / te + 1 - prc_fn((phi + tlag / te) % 1, **prc_params)

    else:
        print("Error in map_modpara_delay")
        print("ts", ts, "te", te, "theta", theta, "tlag", tlag, "allow_interpolated", allow_interpolated)
        raise ValueError("Invalid phase value: {}".format(phi))
    
    phi_next = (phi + delta_phi) % 1
    
    outputs = [phi_next]
    if return_diff:
        outputs.append(delta_phi)
    if return_resetting_bool:
        resetting_bool = (phi >= resetting_bound) and (phi < 1)
        outputs.append(resetting_bool)
        
    return tuple(outputs) if len(outputs) > 1 else outputs[0]


def make_bifurcation_plot(
        f_map,
        param_range,
        phi0=0.2,
        nburn=100,
        nmax=100,
        n_points=200,
        param_name="parameter",
        map_kwargs=None,
        ):
    """
    Generate a bifurcation diagram for a 1D phase map.

    Args:
        f_map: Function of the form f(phi, param, **kwargs) returning the next phi.
        param_range: (min, max) tuple for the parameter sweep.
        phi0: Initial condition for phi.
        nburn: Number of iterations to discard (burn-in).
        nmax: Total iterations to compute.
        n_points: Number of parameter values to evaluate.
        param_name: Name of the varying parameter (for labeling).
        map_kwargs: Dict of other keyword arguments to pass to f_map.

    Returns:
        Plotly Figure object.
    """

    if map_kwargs is None:
        map_kwargs = {}

    param_vals = np.linspace(param_range[0], param_range[1], n_points)
    bifurcation_x = []
    bifurcation_y = []

    for param in param_vals:
        phi = phi0
        orbit = []

        # run burn in period
        for t in range(nburn):
            phi = f_map(phi, param, **map_kwargs)

        # run simulation
        for t in range(nmax):
            phi = f_map(phi, param, **map_kwargs)
            orbit.append(phi)

        bifurcation_x.extend([param] * len(orbit))
        bifurcation_y.extend(orbit)


    fig = go.Figure(
        data=go.Scattergl(
            x=bifurcation_x,
            y=bifurcation_y,
            mode="markers",
            marker=dict(size=1, color="black"),
            showlegend=False,
        )
    )

    fig.update_layout(
        title="Bifurcation Diagram",
        xaxis_title=param_name,
        yaxis_title="Phase",
        template="simple_white",
    )

    return fig, bifurcation_x, bifurcation_y


PRC_PARAMS_PIECEWISE_POLY_A = {'A':60, 'phi_r':0.71, 'B':50, 'S':0.80}

# Figure params
marker_size = 2
linewidth = 1.5
font_size_axes = 34


prc_fn = prc_piecewise_poly

# Patient parameters
theta, te, tlag = 0.4, 2.00, 0.46

# Range of ts values to plot
ts_range = [0.6,1.12]
# Range of tau values to plot
tau_range = [ts/te for ts in ts_range]

# ts values where to draw vertical lines
ts_vertical_lines = [0.67, 0.75, 0.793, 0.87, 1.04]
tau_vertical_lines = [ts/te for ts in ts_vertical_lines]

#--------------
# Make bifurcation plot
#---------------

def f_map(phi, tau):
    te=2.0
    ts = tau*te
    return map_modpara_delay(phi, ts=ts, te=te, tlag=tlag, theta=theta, allow_interpolated=True, 
                             prc_fn=prc_fn, prc_params =PRC_PARAMS_PIECEWISE_POLY_A)


print('Make bifurcation plot')
fig, bifurcation_x, bifurcation_y = make_bifurcation_plot(f_map, param_range=tau_range, nburn=1000, nmax=100, 
                            # n_points=500,
                            n_points=2000,
                            param_name="tau",
                            )
print('Bifurcation plot created')


fig.update_layout(
    title="",
    width=1000,
    height=600,
    font=dict(family="Arial", size=font_size_axes),
    margin=dict(l=20, r=10, t=10, b=10),
)

# update marker size
fig.update_traces(
    selector=dict(type='scattergl', mode='markers'),
    marker=dict(size=marker_size),
)

# Add vertical lines for tau values where run simulations
for tau in tau_vertical_lines:
    fig.add_vline(x=tau, 
                  line=dict(color="rgba(0, 0, 0, 1)", 
                            width=2, 
                            dash="2px,2px",
                            ),
                  layer='above',
                #   y0=0.8,
                  )

fig.update_xaxes(
    range=tau_range,
    # title_standoff=0,
    title="Ratio of sinus to ectopic cycle length (𝜏)",
    title_font=dict(family="Arial", size=font_size_axes),
)
    
fig.update_yaxes(
    range=[-0.05, 1.05],
    # title_standoff=0,
    title="Phase",
    title_font=dict(size=font_size_axes, family="Arial"),
)
fig.show()
# fig.write_html(f"fig_bifurcation_mod_para.html")
# fig.write_image(f"bif_modpara_delay.png", scale=4)

#%% Save bifdiag data
import pickle
bifdiag_parasystole = {'tau': bifurcation_x,
                       'phi': bifurcation_y}
with open('bifdiag_parasystole.pkl', 'wb') as f:
    pickle.dump(bifdiag_parasystole, f)

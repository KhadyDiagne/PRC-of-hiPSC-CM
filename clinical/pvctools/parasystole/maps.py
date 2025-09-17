# src/pvctools/parasystole/maps.py

from pvctools.parasystole.prc import (
    prc_courtemanche_e,
    prc_diagne,
    prc_linear,
)


def map_modpara_delay(
    phi,
    ts=1.0,
    te=2.1,
    theta=0.45,
    tlag=0.4,
    allow_interpolated=True,
    prc_fn=prc_courtemanche_e,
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

def map_periodic_stimulation_of_oscillator(phi,
                                           tau=0.8,
                                           prc_fn=prc_courtemanche_e,
                                           prc_params = None,
                                           return_diff=False):
    """
    Function for the difference equation phi{i+1} = f(phi_{i})
    for periodic stimulation of an oscillator.

    Taken from Glass et al. 1984
    https://journals.aps.org/pra/abstract/10.1103/PhysRevA.29.1348

    Parameters:
    ----------
    phi: current phase value (between 0 and 1)
    tau: ratio of period of stimulation to period of oscillator
    prc_fn: a callable function for the PRC
    prc_params: dict of parameters for the PRC function. If None, uses default PRC parameters

    Returns:
    -------
    phi_next: next phase value after applying the map
    """

    if prc_params is None:
        prc_params = {}

    # Get the next phase value
    delta_phi = tau - prc_fn(phi, **prc_params)
    phi_next = (phi + delta_phi) % 1

    return (phi_next, delta_phi) if return_diff else phi_next


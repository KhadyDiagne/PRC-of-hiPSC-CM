% Get the CLs and PRC of the simulation

function [phi, T] = get_PRC(stim_times, voltage_times)

% Initialize storage for phi and T
phi = NaN(size(stim_times));
T = NaN(size(stim_times));

% Loop through each stimulus time and find nearest Vm crossings
for i = 1:length(stim_times)
    stim_t = stim_times(i);
    
    % Find the last Vm crossing before Istim
    last_idx = find(voltage_times < stim_t, 1, 'last');
    
    % Find the next Vm crossing after Istim
    next_idxs = find(voltage_times > stim_t, 2, 'first');
    
    if ~isempty(last_idx) && length(next_idxs)>=2
        last_Vm_t = voltage_times(last_idx);
        next_Vm_t = voltage_times(next_idxs(1));
        
        % Compute phi (time from last Vm crossing to Istim)
        phi(i) = stim_t - last_Vm_t;
        
        % Compute T (full cycle length from last Vm crossing to next Vm crossing)
        T(i) = next_Vm_t - last_Vm_t;
    end
end

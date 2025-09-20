function tab_Stim = get_phase(tab_Stim, tab_Vm)
%GET_PHASE Computes the time difference between each stimulus and the last preceding AP.
%   tab_Stim = GET_PHASE(tab_Stim, tab_Vm) adds a 'phase' column to the
%   tab_Stim table, where each entry is the time from the stimulus to the
%   most recent activation in tab_Vm.times.

    % Preallocate phase vector
    phase = nan(height(tab_Stim), 1);

    % Loop through each stimulus
    for i = 1:height(tab_Stim)
        stim_t = tab_Stim.times(i);

        % Find the most recent AP before the stimulus
        idx = find(tab_Vm.times < stim_t, 1, 'last');

        if ~isempty(idx)
            last_ap_t = tab_Vm.times(idx);
            phase(i) = stim_t - last_ap_t;
        else
            % No AP before this stimulus
            phase(i) = NaN;
        end
    end

    % Append the result to the stimulus table
    tab_Stim.phase = phase;
end
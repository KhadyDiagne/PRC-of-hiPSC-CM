function APD = get_APD(t, Vm, tab_Vm, apd_percent)
    filtered_times = tab_Vm.times; 
    % Compute APDs
    APD = NaN(size(filtered_times));
    for i = 3:length(filtered_times)
        t_start = filtered_times(i);
        if t_start + 1.5 > t(end)
            continue
        end
        idx_start = find(t >= t_start, 1)-100; %100 data pts is ~ 0.1s
    
        if isempty(idx_start), continue; end
    
        % Define window until next upstroke or end of signal
        if i < length(filtered_times)
            t_end = filtered_times(i+1);
        else
            t_end = t(end);
        end
        idx_end = find(t >= t_end, 1);
        if isempty(idx_end), idx_end = length(t); end
    
        % Segment
        seg_t = t(idx_start:idx_end);
        seg_v = Vm(idx_start:idx_end);
    
        % Compute first derivative (dV/dt)
        dV = diff(seg_v) ./ diff(seg_t);
        dV = [NaN; dV];  % Pad with NaN to match length of segment
    
        % Find baseline voltage before the upstroke (dV/dt ~ 0)
        rest_idx = find(abs(dV) < 0.05, 1, 'last');  % Threshold for near-zero dV/dt
        % if isempty(rest_idx)
        %     V_base = seg_v(1);  % If no "rest" found, use first point in segment
        % else
            V_base = seg_v(rest_idx);  % Estimated baseline
        % end
       
        % Compute V_peak and repolarization level
        V_peak = max(seg_v);
        repol_level = V_peak - (V_peak - V_base)*(apd_percent/100);

        seg_t = t(idx_start+200:idx_end);
        seg_v = Vm(idx_start+200:idx_end); %avoid previous time
        % Find when the signal reaches the repolarization level
        repol_idx = find(seg_v <= repol_level, 1);
        if ~isempty(repol_idx)
            APD(i) = seg_t(repol_idx) - t_start;
        end
    end


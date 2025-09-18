function [tab_CL] = get_CL(t, signal, thold, min_time_gap)
    
    % Find threshold crossings (upstroke detection)
    above = signal > thold;
    crossings_idx = find(diff(above) == 1); % indices where signal crosses from below to above
    
    % Interpolate threshold crossing times
    times = zeros(size(crossings_idx));
    for k = 1:length(crossings_idx)
        i = crossings_idx(k);
        % Linear interpolation: t_cross = t0 + (t1 - t0) * ((thold - y0)/(y1 - y0))
        t0 = t(i);
        t1 = t(i+1);
        y0 = signal(i);
        y1 = signal(i+1);
        times(k) = t0 + (t1 - t0) * (thold - y0) / (y1 - y0);
    end

    if ~isempty(times)
        % Filter out crossings that are too close together
        filtered_times = NaN(size(times));
        filtered_times(1) = times(1);  % First entry always goes in
        k = 1;  % Index for valid entries        
        for i = 2:length(times)
            if times(i) - filtered_times(k) >= min_time_gap
                k = k + 1;
                filtered_times(k) = times(i);
            end
        end

        % Compute cycle lengths
        CL = diff(filtered_times);
        CL = [NaN(length(filtered_times) - length(CL), 1); CL];

        % Store in table
        tab_CL = table(filtered_times, CL, 'VariableNames', {'times', 'CL'});
    else 
        disp('****No Stimulus Found****')
        tab_CL = [];
    end
end

% 
% function [tab_CL] = get_CL(t, signal, thold, min_time_gap)
% 
%     % Find times when signal crosses the threshold (upstroke detection)
%     crossings = (diff(signal > thold) == 1);
%     times = t(crossings); % Extract times of threshold crossing
%     if ~isempty(times)
%         % Filter out crossings that are too close together
%         filtered_times = times(1); % Initialize with the first crossing
%         for i = 2:length(times)
%             if times(i) - filtered_times(end) >= min_time_gap
%                 filtered_times = [filtered_times; times(i)];
%             end
%         end
% 
%         % Compute cycle lengths
%         CL = diff(filtered_times);
% 
%         % Padding to match column lengths
%         CL = [NaN(length(filtered_times) - length(CL), 1); CL]; 
% 
%         % Store in table
%         tab_CL = table(filtered_times, CL, 'VariableNames', {'times', 'CL'});
%     else 
%         disp('****No Stimulus Found****')
%         tab_CL = [];
% 
% 
% end

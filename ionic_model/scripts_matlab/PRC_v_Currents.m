clc, clear
options = odeset('MaxStep',1e-3,'InitialStep',2e-5);
% Original initial state - run the simulations for 800s
Y=[       -0.070    0.32   0.0002  0    0    1     1     1      0      1      0   0.75  0.75  0   0.1    1    0    9.2    0     0.75    0.3     0.9     0.1];
% YNames = {'Vm', 'Ca_SR', 'Cai', 'g', 'd', 'f1', 'f2', 'fCa', 'Xr1', 'Xr2', 'Xs', 'h', 'j', 'm', 'Xf', 'q', 'r', 'Nai', 'm_L', 'h_L', 'RyRa', 'RyRo', 'RyRc'};
% YUnits = {'V',   'mM',   'mM',  '-', '-', '-',  '-',  '-',   '-',   '-',   '-',  '-', '-', '-', '-',  '-', '-', 'mM',   '-',   '-',    '-',    '-',    '-'};

% 0: spontaneous activity. 1: paced.
stimFlag = 1;
temp = 37; % Temperature in ˚C

stim_amplitude = 1.5e-10; %7.5e-10;   % ampere 
stim_frequency = 0.000001;   % per_second (Hz) - one off event
stim_duration = 0.010;   % second
stim_end = 1000.0;   % second


%%
% Current blockers
tDrugApplication = 0;
INaFRedMed = 1;  %ok
INaLRedMed = 1; % ok - no effect!
ICaLRedMed = 1; %ok - some effect
IKrRedMed  = 1; %ok
IKsRedMed  = 1; % ok - no effect!
IK1RedMed = 1; %ok - non monotonic effect!
INaCaRedMed = 1; %ok    
IfRedMed = 1; %ok
ItoRedMed = 1;%ok
INaKRedMeds = 0.4:0.05:1.4;
% 
% temps = [21, 25, 29, 33, 37, 41];
prc_dict = containers.Map('KeyType', 'double', 'ValueType', 'any');
ss = table(INaKRedMeds', [zeros(size(INaKRedMeds))]', [zeros(size(INaKRedMeds))]', 'VariableNames', {'Current', 'CL', 'APD'});

vm_thold = -0.04;
stim_thold = 0;

i = 1;
for INaKRedMed = INaKRedMeds
    fprintf('INaK = %.4f\n', INaKRedMed)
    sim_time = 1200; %simulation duration
    stim_start = 10000; %ie no stim
    [t, Vm, Istim, Ylast] = run_Paci2020(sim_time, Y, options,stimFlag, ...
            tDrugApplication, INaFRedMed, INaLRedMed, ICaLRedMed, ...
            IKrRedMed, IKsRedMed, IK1RedMed, ItoRedMed, INaCaRedMed, INaKRedMed, IfRedMed, ...
            stim_amplitude, stim_frequency, stim_start, stim_end, stim_duration, temp );
    tab_Vm = get_CL(t, Vm, vm_thold, 0.4 );
    apd_percent = 80;
    APD = get_APD(t, Vm, tab_Vm, apd_percent);
    tab_Vm.APD = APD;
    if height(tab_Vm)<50
        ss.CL(i) = nan; 
        ss.APD(i) = nan;
        prc_dict(INaKRedMed) = 'No oscill!';
        fprintf('No oscill! \n')
        i = i +1;
        continue;
    end
    ss.INa(i) = INaKRedMed;
    ss.CL(i) = mean(tab_Vm.CL(end - 20:end), 'omitnan');
    ss.APD(i) = mean(tab_Vm.APD(end - 20:end) , 'omitnan');
    
    i = i +1;
    %--prc parameters
    sim_time = 50; %short sim for prc 
    stim_start = 10000; %ie no stim
    [t, Vm, Istim, last] = run_Paci2020(sim_time, Ylast, options,stimFlag, ...
            tDrugApplication, INaFRedMed, INaLRedMed, ICaLRedMed, ...
            IKrRedMed, IKsRedMed, IK1RedMed, ItoRedMed, INaCaRedMed, INaKRedMed, IfRedMed, ...
            stim_amplitude, stim_frequency, stim_start, stim_end, stim_duration, temp );
    tab_Vm = get_CL(t, Vm, vm_thold, 0.4 );
    if height(tab_Vm)<5
        ss.CL(i) = nan; 
        ss.APD(i) = nan;
        prc_dict(INaKRedMed) = 'No oscill!';
        fprintf('No oscill! \n')
        i = i +1;
        continue;
    end
    iCL = mean(tab_Vm.CL, 'omitnan');
    apd_percent = 80;
    APD = get_APD(t, Vm, tab_Vm, apd_percent);
    tab_Vm.APD = APD;
    
    start_prc = tab_Vm.times(end - 3) - 0.01; %select AP to phase reset
    end_prc = start_prc + tab_Vm.CL(end - 3) + 0.02;
    start_times = start_prc:0.01:end_prc;
    phi = zeros(size(start_times));
    T = zeros(size(start_times));
    c=1;
    tic;
    fprintf('Running PRC...\n')
    for stim_start = start_times
        [t, Vm, Istim, last] = run_Paci2020(sim_time, Ylast, options,stimFlag, ...
            tDrugApplication, INaFRedMed, INaLRedMed, ICaLRedMed, ...
            IKrRedMed, IKsRedMed, IK1RedMed, ItoRedMed, INaCaRedMed, INaKRedMed, IfRedMed, ...
            stim_amplitude, stim_frequency, stim_start, stim_end, stim_duration, temp );
        
        tab_Vm = get_CL(t, Vm, vm_thold, 0.4);
        tab_Stim = get_CL(t, Istim, stim_thold, 0.4);
        [phi(c), T(c)] = get_PRC(tab_Stim.times, tab_Vm.times);
        c = c+1;
    end
    elapsedTime = toc;
    fprintf('PRC Run time: %.4f seconds\n', elapsedTime);

prc_dict(INaKRedMed) = table(phi', T', 'VariableNames', {'phi', 'T'}) ;      

end
prc_dict(999) = ss;
 %% Plot Many PRCs
figure;

% Define marker size and type
marker_size = 10;  
marker_type = 'o';  % MATLAB uses 'o' for circle markers
% Ensure cols is correctly generated for the number of datasets
cols = lines(length(prc_dict));  % Generate enough colors for the datasets

% Initialize the counter for the color index
c = 1;
i = 1;
% Loop over each stimulus amplitude (stim_amps)
for s = prc_dict.keys
    % disp(s{1})
    df_prc = prc_dict(s{1});
    
    % Plot the scatter with the correct color for each dataset
    if istable(df_prc)
        scatter(df_prc.phi/1, ...
            df_prc.T/1, ...
            marker_size + 2, cols(c, :), ...
            marker_type, 'filled', ...
            'DisplayName', num2str(s{1}));
        hold on;
        % Increment the color index
        c = c + 1;
    end
    i = i+1;
end

% Formatting the plot
% xlim([0 1]);
% ylim([0 1.1]);
xlabel('Stimulus Phase', 'FontSize', 16);
ylabel('Normalized Cycle Length', 'FontSize', 16);
title('');

hold off;
 %% Save
function saveTablesAsCSV(dict)
 path = "/Users/khady/Documents/SCHOOL/PYTHON/GWU FIGS/currents_0625/";
    % Extract dictionary keys
    keysArr = dict.keys;

    % Loop through each key and save corresponding table
    for i = 1:length(keysArr)
        keyStr = keysArr{i};  % Use string format

        % Retrieve the table from the dictionary
        tbl = dict(keyStr); 

        % Construct filename
        filename = path+ "dict_prc_INaK" + keyStr + ".csv";

        % Save table as CSV
        if istable(tbl)
            disp(keyStr)
            writetable(tbl, filename);
        end

    end
end
dict_prc = dictionary(prc_dict.keys, prc_dict.values);
saveTablesAsCSV(prc_dict)
fprintf('Data Saved! \n')
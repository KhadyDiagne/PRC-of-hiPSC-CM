% Obtain PRC of default model (Fig4B)

clc, clear
options = odeset('MaxStep',1e-3,'InitialStep',2e-5);
% Original initial state - run the simulations for 800s
Y=[       -0.070    0.32   0.0002  0    0    1     1     1      0      1      0   0.75  0.75  0   0.1    1    0    9.2    0     0.75    0.3     0.9     0.1];
% YNames = {'Vm', 'Ca_SR', 'Cai', 'g', 'd', 'f1', 'f2', 'fCa', 'Xr1', 'Xr2', 'Xs', 'h', 'j', 'm', 'Xf', 'q', 'r', 'Nai', 'm_L', 'h_L', 'RyRa', 'RyRo', 'RyRc'};
% YUnits = {'V',   'mM',   'mM',  '-', '-', '-',  '-',  '-',   '-',   '-',   '-',  '-', '-', '-', '-',  '-', '-', 'mM',   '-',   '-',    '-',    '-',    '-'};

% 0: spontaneous activity. 1: paced.
stimFlag = 1;
temp = 37; % Temperature in ˚C



%% 
% Current blockers
tDrugApplication = 1e5; %time to start drug application
INaFRedMed = 1;
INaLRedMed = 1;
ICaLRedMed = 1;
IKrRedMed  = 1;
IKsRedMed  = 1;
IK1RedMed = 1;
INaCaRedMed = 1;
IfRedMed = 1;
ItoRedMed = 1;
INaKRedMed = 1;

vm_thold = 0.0;
stim_thold = 0;

stim_amplitude = 1.5e-10; % ampere 
stim_frequency = 0.000001;   % per_second (Hz) - one off event
stim_duration = 0.010;   % second
stim_end = 1000.0;   % second

sim_time = 1000; %long sim to get ss
stim_start = 10000; %ie no stim
[t, Vm, Istim, Ylast] = run_Paci2020(sim_time, Y, options,stimFlag, ...
        tDrugApplication, INaFRedMed, INaLRedMed, ICaLRedMed, ...
        IKrRedMed, IKsRedMed, IK1RedMed, ItoRedMed, INaCaRedMed, INaKRedMed, IfRedMed, ...
        stim_amplitude, stim_frequency, stim_start, stim_end, stim_duration, temp );

%--prc parameters
sim_time = 20; %short sim for prc 
stim_start = 10000; %ie no stim
[t, Vm, Istim, last] = run_Paci2020(sim_time, Ylast, options,stimFlag, ...
        tDrugApplication, INaFRedMed, INaLRedMed, ICaLRedMed, ...
        IKrRedMed, IKsRedMed, IK1RedMed, ItoRedMed, INaCaRedMed, INaKRedMed, IfRedMed, ...
        stim_amplitude, stim_frequency, stim_start, stim_end, stim_duration, temp );
tab_Vm = get_CL(t, Vm, vm_thold, 0.3 );
iCL = mean(tab_Vm.CL, 'omitnan');
apd_percent = 80;
APD = get_APD(t, Vm, tab_Vm, apd_percent);
tab_Vm.APD = APD;

start_prc = tab_Vm.times(end - 3) - 0.01; %select AP to phase reset
end_prc = start_prc + tab_Vm.CL(end - 3) + 0.02;
start_times = start_prc:0.01:end_prc; %full prc
%start_times = start_prc+(end_prc-start_prc)*0.59:0.0002:start_prc+(end_prc-start_prc)*0.62; %near discont
dict = containers.Map('KeyType', 'double', 'ValueType', 'any');
dict(999) = table(t,Vm); %no stim trace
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
    
    tab_Vm = get_CL(t, Vm, vm_thold, 0.5);
    tab_Stim = get_CL(t, Istim, stim_thold, 0.4);
    [phi(c), T(c)] = get_PRC(tab_Stim.times, tab_Vm.times);
    dict(phi(c)) = table(t, Vm); %save traces
    c = c+1;
end
elapsedTime = toc;
fprintf('PRC Run time: %.4f seconds\n', elapsedTime);

df_prc = table(phi', T', 'VariableNames', {'phi', 'T'});

%% Plot PRC

% Define marker size and type
marker_size = 20;  
marker_type = 'o';  % MATLAB uses 'o' for circle markers

% Plot scatter
%figure;
hold on;

scatter( ...
    df_prc.phi/iCL, ...
    df_prc.T/iCL, ...
    marker_size,'k', ...
    marker_type, 'filled');

% Formatting
xlim([0 1]);
% ylim([0.5 1.3]);
xlabel('Phase of Stimulus', FontSize=16);
ylabel('Normalized Cycle Length', FontSize=16);
title('');

hold off;

%% Save PRC

%path = "../data/";
%filename = path + "sim_prc_default.csv";
%writetable(df_prc, filename);
%fprintf('Data Saved! \n')

 %% Save Traces for PRC

function saveTablesAsCSV(dict)
 path = "../data/traces_full_062925/";
    % Extract dictionary keys
    keysArr = dict.keys;

    % Loop through each key and save corresponding table
    for i = 1:length(keysArr)
        keyStr = keysArr{i};  % Use string format

        % Retrieve the table from the dictionary
        tbl = dict(keyStr); 

        % Construct filename
        filename = path+ "dict_trace_phi_" + keyStr + ".csv";

        % Save table as CSV
        if istable(tbl)
            % disp(keyStr)
            writetable(tbl, filename);
        end

    end
end

%saveTablesAsCSV(dict)
%fprintf('Data Saved! \n')

% Software implementation of the Paci2020 model of the action potential 
% of human induced pluripotent stem cell-derived cardiomyocytes, 
% used in 10.1016/j.bpj.2020.03.018
%
% This software is provided for NON-COMMERCIAL USE ONLY 
% (read the license included in the zip file).

 clear
options = odeset('MaxStep',1e-3,'InitialStep',2e-5);
% options = odeset();
% Original initial state - run the simulations for 800s
 % Y=[       -0.070    0.32   0.0002  0    0    1     1     1      0      1      0   0.75  0.75  0   0.1    1    0    9.2    0     0.75    0.3     0.9     0.1];

%SS after 1200s no stim - default
Y = [-0.0708288863888844	0.114901444581813	1.96080544987291e-05	0	0.000147880503390642	0.996981173591851	0.999960476078382	0.998837291873988	0.000995610991301535	0.415027110392817	0.0399153134021116	0.655006550193769	0.690250789721340	0.0551024899644479	0.260109181614639	0.798994119660814	0.00690813450889890	9.00171489718582	0.00489241792076101	0.112747308802811	0.0253735092899868	0.00555970955444739	0.993314197633714];
% YNames = {'Vm', 'Ca_SR', 'Cai', 'g', 'd', 'f1', 'f2', 'fCa', 'Xr1', 'Xr2', 'Xs', 'h', 'j', 'm', 'Xf', 'q', 'r', 'Nai', 'm_L', 'h_L', 'RyRa', 'RyRo', 'RyRc'};
% YUnits = {'V',   'mM',   'mM',  '-', '-', '-',  '-',  '-',   '-',   '-',   '-',  '-', '-', '-', '-',  '-', '-', 'mM',   '-',   '-',    '-',    '-',    '-'};

% SS after 1200s no stim - larger delay
% Y = [-0.0660781720268410	0.116299838051975	3.26979789676733e-05	0	0.000292216986509165	0.610942736700144	0.999826298259046	0.998053255415980	0.602736178502981	0.391926606955629	0.0542045841196224	0.479123685367153	0.156867261231855	0.0818407797301899	0.0369153045095592	0.722039302029153	0.00893315219523720	6.74762927474364	0.0119801300852622	0.0207878234120962	0.0389335912890086	0.00582831056127294	0.247273349076617];

% %% SS after 800s, SPONTANEOUS ACTIVITY
% % Obtained with stimFlag = 0;
% Y=[-0.0734525804324366 0.115107956531682 1.76731736262123e-05 0 0.000101671059827320 0.979415292087528 0.999979398897691 0.998948743326411 0.00894672801754690 0.427809818209464 0.0341200913071620 0.736080688718430 0.742052141479516 0.0441025126145443 0.192854555974207 0.829179626325527 0.00601271295586856 9.00417069274294 0.00297784296969314 0.135864730293044 0.0297153296103769 0.000710450936345816 0.948119074119825];

% % %% SS after 800s, PACED ACTIVITY 60 bpm
% % Obtained with stimFlag = 1;
% Y=[-0.0728355157891505 0.0913557555516439 1.43872653122603e-05 0 0.000110683787384210 0.949340465370979 0.999976060466434 0.999139205644439 0.0382014563682725 0.424901672067759 0.0353651944280648 0.718753119421486 0.690593679211056 0.0464107635269389 0.145777035269044 0.822576266207586 0.00620538614856858 7.47583919955928 0.00333628554522903 0.115274016743695 0.0333178801073245 7.23336174318117e-05 0.908585161446109];

%% Current blockers
tDrugApplication = 0;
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
% 0: spontaneous activity. 1: paced.
stimFlag = 1;

% stim_amplitude = 5.5e-10; %7.5e-10;   % ampere 
stim_amplitude = 1.5e-10;
stim_duration = 0.010;   % second
tau = 2.42;
stim_frequency =  (1/1.7126)/(tau);   % per_second (Hz)
% stim_frequency =  (1/1.3893)/(tau); 
% stim_frequency = 0.00001;
stim_start = 10;   % second
stim_end = 2000;   % second

sim_time = 2000; %simulation duration
% start_times = 119:0.01:(119 + 1.69);
% Start timing
tic;
temp = 37; % Temperature in ˚C
[t, Vm, Istim, last]  = run_Paci2020(sim_time, Y, options,stimFlag, ...
            tDrugApplication, INaFRedMed, INaLRedMed, ICaLRedMed, ...
            IKrRedMed, IKsRedMed, IK1RedMed, ItoRedMed, INaCaRedMed, INaKRedMed,  IfRedMed, ...
            stim_amplitude, stim_frequency, stim_start, stim_end, stim_duration, temp );
% End timing and display elapsed time
elapsedTime = toc;
fprintf('Run time: %.4f seconds\n', elapsedTime);
%
%% Plot Simulation
figure;

plot(t, Vm, 'k-', 'LineWidth', 2);
hold on
% 
% dV = diff(Vm) ./ diff(t);
% dV = [NaN; dV];  % Pad with NaN to match length of segment
% plot(t, dV, 'm-', 'LineWidth', 1);
% plot(t, dV, 'k-', 'LineWidth', 1);
grid on;
hold on
% plot(t, Istim, 'r-', 'LineWidth', 1);
% grid on;

% Add labels and title
xlabel('Time (s)');
ylabel('');
title('');

% Set axis limits
xlim([1113 1120]); % Limits for x-axis (time)
% ylim([-80 30]); % Limits for y-axis


% Optionally, enhance visualization
set(gca, 'FontSize', 12);
%legend('I_tot', 'Location', 'Best');

%% Get CL

vm_thold = 0;
tab_Vm = get_CL(t, Vm, vm_thold, 0.5 );
apd_percent = 80;
APD = get_APD(t, Vm, tab_Vm, apd_percent);
tab_Vm.APD = APD;
fprintf('Avg. CL = %.4f\n', mean(tab_Vm.CL(end - 20:end), 'omitnan'))
fprintf('Avg. APD = %.4f\n', mean(tab_Vm.APD(end - 20:end) , 'omitnan'))
stim_thold = 0.1;
tab_Stim = get_CL(t, Istim, stim_thold, 0.4);
tab_Stim = get_phase(tab_Stim, tab_Vm); % Get Phase
%Get Patterns
trans = 30;
N = get_period(tab_Stim.phase(trans:end), 2e-3); %period of time of stim from last oscill
M = sum(tab_Vm.times > tab_Stim.times(end-N) & tab_Vm.times < tab_Stim.times(end)); %number of oscillations in period
rho = M / N;
fprintf('rho = %.2f\n', rho)

%% Plot CL
figure;
% subplot(2,1,1);
%plot(t, Vm_mV, 'b'); 

plot(tab_Vm.times, tab_Vm.CL, 'ko', 'MarkerFaceColor', 'k'); % Vm crossings
hold on;
if ~isempty(tab_Stim)
    for k = 1:length(tab_Stim.times)
        xline(tab_Stim.times(k), 'r', 'LineWidth', 1);  % Red dashed line
    end
end
xlabel('Time (s)'); ylabel('CL (s)');
title('CL plot');
grid on;
% ylim([1.7 3])
xlim([770 850])



%% Get PRC
    %--- ionic PRC
[phi, T] = get_PRC(tab_Stim.times, tab_Vm.times);
df_prc = table (phi, T);

    %--- Th PRC
% [m, p, r,  phi_r, S, N] = deal(70, 1, 0.95, 0.6, 0.95, 200);
[m, p, r, S, phi_r, N] = deal(80, 3.2, 0.58,  0.97, 0.55, 250);
phi_th = 0:0.001:1;
T_th = zeros(size(phi_th));
c=1;
    for phi_0 = phi_th
        T_th(c) = prc_2025(phi_0, m, p, r, S, phi_r, N);
        c = c+1;
    end

% Define marker size and type
marker_size = 10;  
marker_type = 'o';  % MATLAB uses 'o' for circle markers

% Plot scatter
figure;
hold on;
scatter(df_prc.phi/1.71, df_prc.T/1.71, marker_size+2,'k', marker_type, 'filled');
scatter(phi_th, T_th, marker_size-7,'r', marker_type, 'filled');

% Formatting
xlim([0 1]);
ylim([0.5 1.3]);
xlabel('Stimulus Phase', FontSize=16);
ylabel('Normalized Cycle Length', FontSize=16);
title('');

hold off;

%% Plot Ionic currents

A = [t, Vm_mV, INa', m_Na, h_Na, ICaL', IK1', INaCa', INaK', If'];
[~, t_min] = min(abs(t - 840));
[~, t_max] = min(abs(t - 850));
df_A = array2table(A(t_min:t_max, :), ...
    "VariableNames",{'t', 'Vm', 'INa', 'm_Na', 'h_Na', 'ICaL', 'IK1', 'INaCa', 'INaK', 'If'});

[nrows, ncols] = size(A); % Get the size of the matrix
% 
% figure; 
% for i = 1:ncols
%     subplot(ncols, 1, i); % Create subplot in a single column layout
%     plot(t, A(:, i)); % Plot the i-th column
% 
%     xlim([502 506]);
% end


%% Save Data

path = "/Users/khady/Documents/SCHOOL/PYTHON/GWU FIGS/";
filename = path + "tr_ent_2_42.csv";
writetable(table(t, Vm), filename);
filename = path + "tab_Vm_ent_2_42.csv";
writetable(tab_Vm, filename);
filename = path + "tab_Stim_ent_2_42.csv";
writetable(tab_Stim, filename);

% A = table(t, Vm);
% % [~, t_min] = min(abs(results.t - 840));
% % [~, t_max] = min(abs(results.t - 850));
% % save_results = results(t_min:t_max, :);
% path = "/Users/khady/Documents/SCHOOL/PYTHON/GWU FIGS/";
% filename = path + "trace_sim_delay.csv";
% writetable(A, filename);

% path = "/Users/khady/Documents/SCHOOL/PYTHON/GWU FIGS/";
% prc = [df_prc.phi(:), df_prc.T(:)];
% filename = path + "sim_117.csv";
% writematrix(prc, filename);

fprintf('Data Saved! \n')
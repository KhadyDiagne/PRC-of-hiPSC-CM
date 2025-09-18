function [t, Vm, Istim, last] = run_Paci2020(sim_time, Y, options,stimFlag, ...
            tDrugApplication, INaFRedMed, INaLRedMed, ICaLRedMed, ...
            IKrRedMed, IKsRedMed, IK1RedMed, ItoRedMed, INaCaRedMed, INaKRedMed, IfRedMed, ...
            stim_amplitude, stim_frequency, stim_start, stim_end, stim_duration, temp )
    
    [t,Yc] = ode15s(@Paci2020,[0 sim_time],Y, options, stimFlag, ...
            tDrugApplication, INaFRedMed, INaLRedMed, ICaLRedMed, ...
            IKrRedMed, IKsRedMed,IK1RedMed, ItoRedMed,  INaCaRedMed, INaKRedMed, IfRedMed, ...
            stim_amplitude, stim_frequency, stim_start, stim_end, stim_duration, temp );
    % [t,Yc] = ode45(@Paci2020,[0 sim_time],Y, options, stimFlag, ...
    %         tDrugApplication, INaFRedMed, INaLRedMed, ICaLRedMed, ...
    %         IKrRedMed, IKsRedMed,IK1RedMed, ItoRedMed, INaCaRedMed, INaKRedMed, IfRedMed, ...
    %         stim_amplitude, stim_frequency, stim_start, stim_end, stim_duration, temp );
    % YNames = {'Vm', 'Ca_SR', 'Cai', 'g', 'd', 'f1', 'f2', 'fCa', 'Xr1', 'Xr2', 'Xs', 'h', 'j', 'm', 'Xf', 'q', 'r', 'Nai', 'm_L', 'h_L', 'RyRa', 'RyRo', 'RyRc'};
    % YUnits = {'V',   'mM',   'mM',  '-', '-', '-',  '-',  '-',   '-',   '-',   '-',  '-', '-', '-', '-',  '-', '-', 'mM',   '-',   '-',    '-',    '-',    '-'};
    last = Yc(end,:);
    Vm   = Yc(:,1);
    % m_Na = Yc(:,14);
    % h_Na = Yc(:,12);
    % j_Na = Yc(:,13);
    % % dVm  = [0; diff(Vm)./diff(t)];
    % % caSR = Yc(:,2);
    % % Cai  = Yc(:,3);
    % % Nai  = Yc(:,18);
    % %
    % INa = zeros(1,size(Yc,1))';
    % If = zeros(1,size(Yc,1))';
    % ICaL = zeros(1,size(Yc,1))';
    % Ito = zeros(1,size(Yc,1))';
    % IKs = zeros(1,size(Yc,1))';
    % IKr = zeros(1,size(Yc,1))';
    % IK1 = zeros(1,size(Yc,1))';
    % INaCa = zeros(1,size(Yc,1))';
    % INaK = zeros(1,size(Yc,1))';
    % IpCa = zeros(1,size(Yc,1))';
    % IbNa = zeros(1,size(Yc,1))';
    % IbCa = zeros(1,size(Yc,1))';
    % Irel = zeros(1,size(Yc,1))';
    % Iup = zeros(1,size(Yc,1))';
    % Ileak = zeros(1,size(Yc,1))';
    Istim = zeros(1,size(Yc,1))';
    % INaL = zeros(1,size(Yc,1))';
    % 
    for i= 1:size(Yc,1)
    [~, dati]    = Paci2020(t(i), Yc(i,:), stimFlag, tDrugApplication, ...
        INaFRedMed, INaLRedMed, ICaLRedMed, IKrRedMed, IKsRedMed, IK1RedMed,...
        ItoRedMed, INaCaRedMed, INaKRedMed, IfRedMed, stim_amplitude, stim_frequency, stim_start, ...
        stim_end, stim_duration, temp);
    %     INa(i)   = dati(1);
    %     If(i)    = dati(2);
    %     ICaL(i)  = dati(3);
    %     Ito(i)   = dati(4);
    %     IKs(i)   = dati(5);
    %     IKr(i)   = dati(6);
    %     IK1(i)   = dati(7);
    %     INaCa(i) = dati(8);
    %     INaK(i)  = dati(9);
    %     IpCa(i)  = dati(10);
    %     IbNa(i)  = dati(11);
    %     IbCa(i)  = dati(12);
    %     Irel(i)  = dati(13);
    %     Iup(i)   = dati(14);
    %     Ileak(i) = dati(15); 
        Istim(i) = dati(16);
    %     INaL(i)  = dati(19);
    end
    % 
    % mat_correnti = [INa'; If'; ICaL'; Ito'; IKs'; IKr'; IK1'; INaCa'; INaK'; IpCa'; IbNa'; IbCa'; Istim'; INaL'];
    % I_tot=sum(mat_correnti)';
    % results      = table(t, Vm,  I_tot, INa, m_Na, h_Na, j_Na, If, ICaL, Ito, IKs, IKr, IK1, INaCa, INaK, IpCa, IbNa, IbCa, Istim, INaL);

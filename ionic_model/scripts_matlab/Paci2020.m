% Software implementation of the Paci2020 model of the action potential 
% of human induced pluripotent stem cell-derived cardiomyocytes, 
% used in 10.1016/j.bpj.2020.03.018
%
% This software is provided for NON-COMMERCIAL USE ONLY 
% (read the license included in the zip file).


% Edited by Khady Diagne in July 2025 (added q10 coeffs for temperature
% considerations according Table S1 of Paci 2020, and made all current conductances variables xxRedMed)

function [dY, dati] = Paci2020(time, Y, stimFlag, tDrugApplication, ...
    INaFRedMed, INaLRedMed, ICaLRedMed, IKrRedMed, IKsRedMed, IK1RedMed, ItoRedMed, INaCaRedMed,INaKRedMed, IfRedMed, ...
    stim_amplitude, stim_frequency, stim_start, stim_end, stim_duration, temp)

%-------------------------------------------------------------------------------
% State variables
%-------------------------------------------------------------------------------

% 1: Vm (volt) (in Membrane)
% 2: Ca_SR (millimolar) (in calcium_dynamics)
% 3: Cai (millimolar) (in calcium_dynamics)
% NOT USED 4: g (dimensionless) (in calcium_dynamics)
% 5: d (dimensionless) (in i_CaL_d_gate)
% 6: f1 (dimensionless) (in i_CaL_f1_gate)
% 7: f2 (dimensionless) (in i_CaL_f2_gate)
% 8: fCa (dimensionless) (in i_CaL_fCa_gate)
% 9: Xr1 (dimensionless) (in i_Kr_Xr1_gate)
% 10: Xr2 (dimensionless) (in i_Kr_Xr2_gate)
% 11: Xs (dimensionless) (in i_Ks_Xs_gate)
% 12: h (dimensionless) (in i_Na_h_gate)
% 13: j (dimensionless) (in i_Na_j_gate)
% 14: m (dimensionless) (in i_Na_m_gate)
% 15: Xf (dimensionless) (in i_f_Xf_gate)
% 16: q (dimensionless) (in i_to_q_gate)
% 17: r (dimensionless) (in i_to_r_gate)
% 18: Nai (millimolar) (in sodium_dynamics)
% 19: m_L (dimensionless) (in i_NaL_m_gate)
% 20: h_L (dimensionless) (in i_NaL_h_gate)
% 21: RyRa (dimensionless) (in calcium_dynamics)
% 22: RyRo (dimensionless) (in calcium_dynamics)
% 23: RyRc (dimensionless) (in calcium_dynamics)

%% Constants
F = 96485.3415;     % coulomb_per_mole (in model_parameters)
R = 8.314472;       % joule_per_mole_kelvin (in model_parameters)
T = temp + 273; %303; %310.0;          % kelvin (in model_parameters) %37°C

%% Cell geometry
V_SR = 583.73;        % micrometre_cube (in model_parameters)
Vc   = 8800.0;        % micrometre_cube (in model_parameters)
Cm   = 9.87109e-11;   % farad (in model_parameters)

%% Extracellular concentrations
Nao = 151; %15135.0; % millimolar (in model_parameters)
Ko  = 5.4;   % millimolar (in model_parameters)
Cao = 1.8; %1.833;   % millimolar (in model_parameters)

%% Intracellular concentrations
% Naio = 10 mM Y(18)
Ki = 150.0;   % millimolar (in model_parameters)
% Cai  = 0.0002 mM Y(3)
% caSR = 0.3 mM Y(2)

% time (second)

%% Nernst potential
E_Na = R*T/F*log(Nao/Y(18));
E_Ca = 0.5*R*T/F*log(Cao/Y(3));
E_K  = R*T/F*log(Ko/Ki);
PkNa = 0.03;   % dimensionless (in electric_potentials)
E_Ks = R*T/F*log((Ko+PkNa*Nao)/(Ki+PkNa*Y(18)));

%% INa adapted from DOI:10.3389/fphys.2018.00080
g_Na        = ((time<tDrugApplication)*1+(time >= tDrugApplication)*INaFRedMed)*6447.1896;
i_Na        =  g_Na*Y(14)^3.0*Y(12)*Y(13)*(Y(1) - E_Na);
q10_Na      = 2^((T - 310)/10);

m_inf       = 1 / (1 + exp((Y(1)*1000 + 39)/-11.2));
tau_m       = (1/q10_Na) * (0.00001 + 0.00013*exp(-((Y(1)*1000 + 48)/15)^2) + 0.000045 / (1 + exp((Y(1)*1000 + 42)/-5)));
dY(14, 1)   = (m_inf-Y(14))/tau_m;

h_inf       = 1 / (1 + exp((Y(1)*1000 + 66.5)/6.8));
tau_h       = (1/q10_Na) * (0.00007 + 0.034 / (1 + exp((Y(1)*1000 + 41)/5.5) + exp(-(Y(1)*1000 + 41)/14)) + 0.0002 / (1 + exp(-(Y(1)*1000 + 79)/14)));
dY(12, 1)   = (h_inf-Y(12))/tau_h;

j_inf       = h_inf;
tau_j       = (1/q10_Na) * (10*(0.0007 + 0.15 / (1 + exp((Y(1)*1000 + 41)/5.5) + exp(-(Y(1)*1000 + 41)/14)) + 0.002 / (1 + exp(-(Y(1)*1000 + 79)/14))));
dY(13, 1)   = (j_inf-Y(13))/tau_j;


%% INaL
myCoefTauM  = 1;
tauINaL     = 200; %ms
GNaLmax     = ((time<tDrugApplication)*1+(time >= tDrugApplication)*INaLRedMed)* 2.3*7.5; %(S/F)
Vh_hLate    = 87.61;
i_NaL       = GNaLmax* Y(19)^(3)*Y(20)*(Y(1)-E_Na);
q10_NaL     = 2.2^((T - 310)/10);

m_inf_L     = 1/(1+exp(-(Y(1)*1000+42.85)/(5.264)));
alpha_m_L   = 1/(1+exp((-60-Y(1)*1000)/5));
beta_m_L    = 0.1/(1+exp((Y(1)*1000+35)/5))+0.1/(1+exp((Y(1)*1000-50)/200));
tau_m_L     = (1/q10_NaL) * (1/1000 * myCoefTauM*alpha_m_L*beta_m_L);
dY(19, 1)   = (m_inf_L-Y(19))/tau_m_L;

h_inf_L     = 1/(1+exp((Y(1)*1000+Vh_hLate)/(7.488)));
tau_h_L     = (1/q10_NaL) * (1/1000 * tauINaL);
dY(20, 1)   = (h_inf_L-Y(20))/tau_h_L;

%% If adapted from DOI:10.3389/fphys.2018.00080
g_f         = ((time<tDrugApplication)*1+(time >= tDrugApplication)*IfRedMed)*22.2763088;
fNa         = 0.37;
fK          = 1 - fNa;
i_fK        = fK*g_f*Y(15)*(Y(1) - E_K);
i_fNa       = fNa*g_f*Y(15)*(Y(1) - E_Na);
i_f         = i_fK + i_fNa;
q10_f      = 4.5^((T - 310)/10);

Xf_infinity = 1.0/(1.0 + exp((Y(1)*1000 + 69)/8));
tau_Xf      = (1/q10_f) * (5600 / (1 + exp((Y(1)*1000 + 65)/7) + exp(-(Y(1)*1000 + 65)/19)));
dY(15, 1)   = 1000*(Xf_infinity-Y(15))/tau_Xf;

%% ICaL
g_CaL       = ((time<tDrugApplication)*1+(time >= tDrugApplication)*ICaLRedMed) * 8.635702e-5;   % metre_cube_per_F_per_s (in i_CaL)
i_CaL       = g_CaL*4.0*Y(1)*F^2.0/(R*T)*(Y(3)*exp(2.0*Y(1)*F/(R*T))-0.341*Cao)/(exp(2.0*Y(1)*F/(R*T))-1.0)*Y(5)*Y(6)*Y(7)*Y(8);
q10_CaL     = 2.10^((T - 310)/10);

d_infinity  = 1.0/(1.0+exp(-(Y(1)*1000.0+9.1)/7.0));
alpha_d     = 0.25+1.4/(1.0+exp((-Y(1)*1000.0-35.0)/13.0));
beta_d      = 1.4/(1.0+exp((Y(1)*1000.0+5.0)/5.0));
gamma_d     = 1.0/(1.0+exp((-Y(1)*1000.0+50.0)/20.0));
tau_d       = (1/q10_CaL) * ((alpha_d*beta_d+gamma_d)*1.0/1000.0);
dY(5, 1)    = (d_infinity-Y(5))/tau_d;

f1_inf      = 1.0/(1.0+exp((Y(1)*1000.0+26.0)/3.0));
if (f1_inf-Y(6) > 0.0)
    constf1 = 1.0+1433.0*(Y(3)-50.0*1.0e-6);
else
    constf1 = 1.0;
end
tau_f1      = (1/q10_CaL) * ((20.0+1102.5*exp(-((Y(1)*1000.0+27.0)/15.0)^2.0)+200.0/(1.0+exp((13.0-Y(1)*1000.0)/10.0))+180.0/(1.0+exp((30.0+Y(1)*1000.0)/10.0)))*constf1/1000.0);
dY(6, 1)    = (f1_inf-Y(6))/tau_f1;

f2_inf      = 0.33+0.67/(1.0+exp((Y(1)*1000.0+32.0)/4.0));
constf2     = 1.0;
tau_f2      = (1/q10_CaL) * ((600.0*exp(-(Y(1)*1000.0+25.0)^2.0/170.0)+31.0/(1.0+exp((25.0-Y(1)*1000.0)/10.0))+16.0/(1.0+exp((30.0+Y(1)*1000.0)/10.0)))*constf2/1000.0);
dY(7, 1)    = (f2_inf-Y(7))/tau_f2;

alpha_fCa   = 1.0/(1.0+(Y(3)/0.0006)^8.0);
beta_fCa    = 0.1/(1.0+exp((Y(3)-0.0009)/0.0001));
gamma_fCa   = 0.3/(1.0+exp((Y(3)-0.00075)/0.0008));
fCa_inf     = (alpha_fCa+beta_fCa+gamma_fCa)/1.3156;
if ((Y(1) > -0.06) && (fCa_inf > Y(8)))
    constfCa = 0.0;
else
    constfCa = 1.0;
end
tau_fCa     = (1/q10_CaL) * 0.002;   % second (in i_CaL_fCa_gate)
dY(8, 1)    = constfCa*(fCa_inf-Y(8))/tau_fCa;

%% Ito
g_to        = ((time<tDrugApplication)*1+(time >= tDrugApplication)*ItoRedMed)*29.9038;   % S_per_F (in i_to)
i_to        = g_to*(Y(1)-E_K)*Y(16)*Y(17);
q10_to      = 2.0^((T - 310)/10);

q_inf       = 1.0/(1.0+exp((Y(1)*1000.0+53.0)/13.0));
tau_q       = (1/q10_to) * ((6.06+39.102/(0.57*exp(-0.08*(Y(1)*1000.0+44.0))+0.065*exp(0.1*(Y(1)*1000.0+45.93))))/1000.0);
dY(16, 1)   = (q_inf-Y(16))/tau_q;

r_inf       = 1.0/(1.0+exp(-(Y(1)*1000.0-22.3)/18.75));
tau_r       = (1/q10_to) * ((2.75352+14.40516/(1.037*exp(0.09*(Y(1)*1000.0+30.61))+0.369*exp(-0.12*(Y(1)*1000.0+23.84))))/1000.0);
dY(17, 1)   = (r_inf-Y(17))/tau_r;

%% IKs
g_Ks        = ((time<tDrugApplication)*1+(time >= tDrugApplication)*IKsRedMed)*2.041;   % S_per_F (in i_Ks)
i_Ks        = g_Ks*(Y(1)-E_Ks)*Y(11)^2.0*(1.0+0.6/(1.0+(3.8*0.00001/Y(3))^1.4));
q10_Ks      = 2.0^((T - 310)/10);

Xs_infinity = 1.0/(1.0+exp((-Y(1)*1000.0-20.0)/16.0));
alpha_Xs    = 1100.0/sqrt(1.0+exp((-10.0-Y(1)*1000.0)/6.0));
beta_Xs     = 1.0/(1.0+exp((-60.0+Y(1)*1000.0)/20.0));
tau_Xs      = (1/q10_Ks) * (1.0*alpha_Xs*beta_Xs/1000.0);
dY(11, 1)   = (Xs_infinity-Y(11))/tau_Xs;

%% IKr
L0           = 0.025;   % dimensionless (in i_Kr_Xr1_gate)
Q            = 2.3;     % dimensionless (in i_Kr_Xr1_gate)
g_Kr         = ((time<tDrugApplication)*1+(time >= tDrugApplication)*IKrRedMed)*29.8667;   % S_per_F (in i_Kr)
i_Kr         = g_Kr*(Y(1)-E_K)*Y(9)*Y(10)*sqrt(Ko/5.4);
q10_Kr_act      = 4.55^((T - 310)/10);
q10_Kr_inact      = 3.08^((T - 310)/10);


V_half       = 1000.0*(-R*T/(F*Q)*log((1.0+Cao/2.6)^4.0/(L0*(1.0+Cao/0.58)^4.0))-0.019);

Xr1_inf      = 1.0/(1.0+exp((V_half-Y(1)*1000.0)/4.9));
alpha_Xr1    = 450.0/(1.0+exp((-45.0-Y(1)*1000.0)/10.0));
beta_Xr1     = 6.0/(1.0+exp((30.0+Y(1)*1000.0)/11.5));
tau_Xr1      = (1/q10_Kr_act) * (1.0*alpha_Xr1*beta_Xr1/1000.0);
dY(9, 1)     = (Xr1_inf-Y(9))/tau_Xr1;

Xr2_infinity = 1.0/(1.0+exp((Y(1)*1000.0+88.0)/50.0));
alpha_Xr2    = 3.0/(1.0+exp((-60.0-Y(1)*1000.0)/20.0));
beta_Xr2     = 1.12/(1.0+exp((-60.0+Y(1)*1000.0)/20.0));
tau_Xr2      = (1/q10_Kr_inact) * (1.0*alpha_Xr2*beta_Xr2/1000.0);
dY(10, 1)    = (Xr2_infinity-Y(10))/tau_Xr2;

%% IK1
alpha_K1    = 3.91/(1.0+exp(0.5942*(Y(1)*1000.0-E_K*1000.0-200.0)));
beta_K1     = (-1.509*exp(0.0002*(Y(1)*1000.0-E_K*1000.0+100.0))+exp(0.5886*(Y(1)*1000.0-E_K*1000.0-10.0)))/(1.0+exp(0.4547*(Y(1)*1000.0-E_K*1000.0)));
XK1_inf     = alpha_K1/(alpha_K1+beta_K1);
g_K1        = ((time<tDrugApplication)*1+(time >= tDrugApplication)*IK1RedMed)*28.1492;   % S_per_F (in i_K1)
i_K1        = g_K1*XK1_inf*(Y(1)-E_K)*sqrt(Ko/5.4);

%% INaCa
KmCa        = 1.38;   % millimolar (in i_NaCa)
KmNai       = 87.5;   % millimolar (in i_NaCa)
Ksat        = 0.1;    % dimensionless (in i_NaCa)
gamma       = 0.35;   % dimensionless (in i_NaCa)
alpha       = 2.16659;
kNaCa      = ((time<tDrugApplication)*1+(time >= tDrugApplication)*INaCaRedMed) * 6514.47574;   % A_per_F (in i_NaCa)
i_NaCa      = kNaCa*(exp(gamma*Y(1)*F/(R*T))*Y(18)^3.0*Cao-exp((gamma-1.0)*Y(1)*F/(R*T))*Nao^3.0*Y(3)*alpha)/((KmNai^3.0+Nao^3.0)*(KmCa+Cao)*(1.0+Ksat*exp((gamma-1.0)*Y(1)*F/(R*T))));

%% INaK
Km_K        = 1.0;    % millimolar (in i_NaK)
Km_Na       = 40.0;   % millimolar (in i_NaK)
PNaK        = ((time<tDrugApplication)*1+(time >= tDrugApplication)*INaKRedMed)*2.74240;% A_per_F (in i_NaK)
i_NaK       = PNaK*Ko/(Ko+Km_K)*Y(18)/(Y(18)+Km_Na)/(1.0+0.1245*exp(-0.1*Y(1)*F/(R*T))+0.0353*exp(-Y(1)*F/(R*T)));

%% IpCa
KPCa        = 0.0005;   % millimolar (in i_PCa)
g_PCa       = 0.4125;   % A_per_F (in i_PCa)
i_PCa       = g_PCa*Y(3)/(Y(3)+KPCa);

%% Background currents
g_b_Na      = 1.14;         % S_per_F (in i_b_Na)
i_b_Na      = g_b_Na*(Y(1)-E_Na);

g_b_Ca      = 0.8727264;    % S_per_F (in i_b_Ca)
i_b_Ca      = g_b_Ca*(Y(1)-E_Ca);

%% Sarcoplasmic reticulum
VmaxUp		= 0.82205;
Kup			=  4.40435e-4;
i_up        = VmaxUp/(1.0+Kup^2.0/Y(3)^2.0);

V_leak		= 4.48209e-4;
i_leak      = (Y(2)-Y(3))*V_leak;

dY(4, 1)    = 0;

% RyR
g_irel_max	= 55.808061;
RyRa1       = 0.05169;
RyRa2       = 0.050001;
RyRahalf    = 0.02632;
RyRohalf    = 0.00944;
RyRchalf    = 0.00167;

RyRSRCass   = (1 - 1/(1 +  exp((Y(2)-0.3)/0.1)));
i_rel       = g_irel_max*RyRSRCass*Y(22)*Y(23)*(Y(2)-Y(3));
q10_rel      = 2^((T - 310)/10);

RyRainfss   = RyRa1-RyRa2/(1 + exp((1000*Y(3)-(RyRahalf))/0.0082));
RyRtauadapt = (1/q10_rel) * 1; %s
dY(21,1)    = (RyRainfss- Y(21))/RyRtauadapt;

RyRoinfss   = (1 - 1/(1 +  exp((1000*Y(3)-(Y(21)+ RyRohalf))/0.003)));
if (RyRoinfss>= Y(22))
    RyRtauact = (1/q10_rel) * 18.75e-3;       %s
else
    RyRtauact = (1/q10_rel) *0.1*18.75e-3;   %s
end
dY(22,1)    = (RyRoinfss- Y(22))/(RyRtauact);

RyRcinfss   = (1/(1 + exp((1000*Y(3)-(Y(21)+RyRchalf))/0.001)));
if (RyRcinfss>= Y(23))
    RyRtauinact = (1/q10_rel) * 2*87.5e-3;    %s
else
    RyRtauinact = (1/q10_rel) * 87.5e-3;      %s
end
dY(23,1)    = (RyRcinfss- Y(23))/(RyRtauinact);



%% Ca2+ buffering
Buf_C       = 0.25;   % millimolar (in calcium_dynamics)
Buf_SR      = 10.0;   % millimolar (in calcium_dynamics)
Kbuf_C      = 0.001;   % millimolar (in calcium_dynamics)
Kbuf_SR     = 0.3;   % millimolar (in calcium_dynamics)
Cai_bufc    = 1.0/(1.0+Buf_C*Kbuf_C/(Y(3)+Kbuf_C)^2.0);
Ca_SR_bufSR = 1.0/(1.0+Buf_SR*Kbuf_SR/(Y(2)+Kbuf_SR)^2.0);

%% Ionic concentrations
%Nai
dY(18, 1)   = -Cm*(i_Na+i_NaL+i_b_Na+3.0*i_NaK+3.0*i_NaCa+i_fNa)/(F*Vc*1.0e-18);
%Cai
dY(3, 1)    = Cai_bufc*(i_leak-i_up+i_rel-(i_CaL+i_b_Ca+i_PCa-2.0*i_NaCa)*Cm/(2.0*Vc*F*1.0e-18));
%caSR
dY(2, 1)    = Ca_SR_bufSR*Vc/V_SR*(i_up-(i_rel+i_leak));

%% Stimulation
% i_stim_Amplitude 		= 5.5e-10;%7.5e-10;   % ampere (in stim_mode)
i_stim_Amplitude        = stim_amplitude;
% i_stim_End 			= 1000.0;   % second (in stim_mode)
i_stim_End 				= stim_end;
% i_stim_PulseDuration	= 0.005;   % second (in stim_mode)
i_stim_PulseDuration	= stim_duration;
% i_stim_Start 			= 0.0;   % second (in stim_mode)
i_stim_Start 			= stim_start;
% i_stim_frequency        = 60.0;   % per_second (ie Hz!?, per_minute maybe)  (in stim_mode) -- this
% doesnt make sense? 60BPM is NOT 60Hz? (its 1Hz!)
i_stim_frequency        = stim_frequency;
stim_flag 				= stimFlag;   % dimensionless (in stim_mode)
% i_stim_Period 			= 60.0/i_stim_frequency; %why the 60..? period = 1/freq
i_stim_Period 			= 1/i_stim_frequency;

if stim_flag~=0 && stim_flag~=1
error('Paci2020: wrong pacing! stimFlag can be only 0 (spontaneous) or 1 (paced)');
end

if ((time >= i_stim_Start) && (time <= i_stim_End) && (time-i_stim_Start-floor((time-i_stim_Start)/i_stim_Period)*i_stim_Period <= i_stim_PulseDuration))
    i_stim = stim_flag*i_stim_Amplitude/Cm;
else
    i_stim = 0.0;
end

%% Membrane potential
dY(1, 1) = -(i_K1+i_to+i_Kr+i_Ks+i_CaL+i_NaK+i_Na+i_NaL+i_NaCa+i_PCa+i_f+i_b_Na+i_b_Ca-i_stim);

%% Output variables
IK1     = i_K1;
Ito     = i_to;
IKr     = i_Kr;
IKs     = i_Ks;
ICaL    = i_CaL;
INaK    = i_NaK;
INa     = i_Na;
INaCa   = i_NaCa;
IpCa    = i_PCa;
If      = i_f;
IbNa    = i_b_Na;
IbCa    = i_b_Ca;
Irel    = i_rel;
Iup     = i_up;
Ileak   = i_leak;
Istim   = i_stim;
INaL    = i_NaL;

dati = [INa, If, ICaL, Ito, IKs, IKr, IK1, INaCa, INaK, IpCa, IbNa, IbCa, Irel, Iup, Ileak, Istim, E_K, E_Na, INaL];

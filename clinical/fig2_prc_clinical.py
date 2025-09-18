# **************************************************************************** #
#                                                                              #
#                                                         :::      ::::::::    #
#    fig2_prc_clinical.py                               :+:      :+:    :+:    #
#                                                     +:+ +:+         +:+      #
#    By: tbury <tbury>                              +#+  +:+       +#+         #
#                                                 +#+#+#+#+#+   +#+            #
#    Created: 2025/09/17 16:38:10 by tbury             #+#    #+#              #
#    Updated: 2025/09/18 09:50:44 by tbury            ###   ########.fr        #
#                                                                              #
# **************************************************************************** #


from pvctools.core.patient import PatientRecord
from pvctools.beat_analysis.viz.prc import make_prc_plot

record_id = "AC5137"
cohort = "ubc_registry"
data_root = "clinical/data"
remote = False

tlag = 0.43
S = 0.80
te = 1.95
tmin = 125
tmax = 130

# Load the clinical data
p = PatientRecord(record_id, cohort, remote=remote, data_root=data_root)
p.load_hea_file()

### Load annotation and signal data
sampfrom = int(p.sample_freq * 60 * 60 * tmin)
sampto = int(p.sample_freq * 60 * 60 * tmax)
p.load_ann_file(sampfrom=sampfrom, sampto=sampto)
p.process_intervals()
p.compute_pvc_nn(window="30s")
df_pvc = p.df_pvc_nn
assert df_pvc is not None

# Get sections that are exlusively bigmeiny
idx_bigeminy = df_pvc[df_pvc["repeating_seq"] == "(1)"]["idx"]
idx_trigeminy = df_pvc[df_pvc["repeating_seq"] == "(2)"]["idx"]

# Make prc plot directly from df_beats
tmin = 126
tmax = 128
df_beats = p.df_beats
assert df_beats is not None
df_beats_plot = df_beats[
    df_beats["idx_30s"].isin(idx_bigeminy) | df_beats["idx_30s"].isin(idx_trigeminy)
].copy()
df_beats_plot["rr_interval"] = (
    df_beats_plot["rr_interval"] / p.sample_freq
)  # Convert to seconds
sampfrom = int(p.sample_freq * 60 * 60 * tmin)
sampto = int(p.sample_freq * 60 * 60 * tmax)
df_beats_plot = df_beats_plot[df_beats_plot["sample"] > sampfrom]
df_beats_plot = df_beats_plot[df_beats_plot["sample"] < sampto]

fig = make_prc_plot(df_beats=df_beats_plot, tlag=tlag, S=S)

# update marker for bigeminy trace to be black
marker_size = 4
fig.update_traces(marker=dict(color="black", size=marker_size), selector=0)
fig.update_traces(marker=dict(color="gray", size=marker_size), selector=1)

fig.update_xaxes(
    # range=[0, 1.5],
    range=[0.85, 1.25],
    title=dict(text="VN interval (s)", standoff=10),
    title_font=dict(size=14, family="Helvetica"),
)
fig.update_yaxes(
    range=[1.4, 2.39],
    title=dict(text="VV interval (s)", standoff=10),
    title_font=dict(size=14, family="Helvetica"),
)

# Save fig as png for paper
dpi = 300  # dots per inch
scale = dpi / 96  # scale factor for high DPI

fig_width_cm = 18.4 / 2  # 1/3 of page width
fig_width_inches = fig_width_cm / 2.54  # convert cm to inches
fig_width_pixels = int(fig_width_inches * 96)
print(f"Figure width in pixels: {fig_width_pixels}, scale: {scale}")

fig.update_layout(
    template="simple_white",
    width=fig_width_pixels,
    height=fig_width_pixels * 1.0,
    title=None,
    font=dict(family="Helvetica", size=14),
    margin=dict(l=0, r=5, t=5, b=0),
    showlegend=False,
)
fig.write_image("clinical/figures/fig2_prc_clinical.png", scale=scale)

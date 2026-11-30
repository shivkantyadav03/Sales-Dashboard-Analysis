"""Exploratory standardized K-Means customer segmentation."""

import plotly.express as px
import streamlit as st

from src.segmentation import enrich_cluster_profiles, evaluate_cluster_counts, fit_customer_segments
from src.ui import configure_page, load_page_data, section_heading


@st.cache_data(show_spinner=False)
def _cached_evaluation(frame):
    return evaluate_cluster_counts(frame)


@st.cache_data(show_spinner=False)
def _cached_segmentation(frame, n_clusters):
    return fit_customer_segments(frame, n_clusters=n_clusters)


configure_page("AI Customer Segmentation")
df, _engine, _source_name = load_page_data()
section_heading("Customer Segmentation")

evaluations = _cached_evaluation(df)
recommended_k = int(
    evaluations.sort_values(["silhouette_score", "k"], ascending=[False, True]).iloc[0]["k"]
)
selected_k = st.selectbox(
    "Number of clusters (k)",
    options=evaluations["k"].astype(int).tolist(),
    index=evaluations["k"].astype(int).tolist().index(recommended_k),
    help="The default is the candidate with the highest silhouette score; compare it with other values before interpreting.",
)
result = _cached_segmentation(df, selected_k)
profiles = enrich_cluster_profiles(result.profiles, result.assignments)

a, b, c = st.columns(3)
a.metric("Customers segmented", f"{len(result.assignments):,}")
b.metric("Clusters", result.selected_k)
c.metric("Silhouette score", f"{result.selected_silhouette:.3f}")
left, right = st.columns(2)
with left:
    st.subheader("Candidate cluster evaluation")
    fig = px.line(
        result.evaluations, x="k", y="silhouette_score", markers=True,
        labels={"k": "Number of clusters (k)", "silhouette_score": "Silhouette score"},
    )
    fig.add_vline(x=selected_k, line_dash="dash", line_color="#e07a5f")
    st.plotly_chart(fig, use_container_width=True)
with right:
    st.subheader("Elbow / inertia comparison")
    fig = px.line(
        result.evaluations, x="k", y="inertia", markers=True,
        labels={"k": "Number of clusters (k)", "inertia": "Within-cluster inertia"},
    )
    fig.add_vline(x=selected_k, line_dash="dash", line_color="#e07a5f")
    st.plotly_chart(fig, use_container_width=True)

st.subheader("Cluster distribution")
profiles["percentage"] = profiles["customer_count"] / profiles["customer_count"].sum() * 100
fig = px.bar(
    profiles, x="descriptive_label", y="customer_count", color="descriptive_label",
    hover_data={"percentage": ":.2f", "customer_count": ":,"},
    labels={"descriptive_label": "Measured profile label", "customer_count": "Unique customers",
            "percentage": "Customers (%)"},
)
fig.update_layout(showlegend=False)
st.plotly_chart(fig, use_container_width=True)
distribution = profiles[["cluster", "descriptive_label", "customer_count", "percentage"]].rename(
    columns={"customer_count": "Customers", "percentage": "Customers (%)"}
)
st.dataframe(distribution.round({"Customers (%)": 2}), use_container_width=True, hide_index=True)

st.subheader("Cluster profiles")
selected_clusters = st.multiselect(
    "Filter profile and PCA visualizations by cluster",
    options=profiles["cluster"].astype(int).tolist(),
    default=profiles["cluster"].astype(int).tolist(),
    format_func=lambda value: (
        f"Cluster {value} — "
        f"{profiles.loc[profiles['cluster'] == value, 'descriptive_label'].iloc[0]}"
    ),
)
visible_profiles = profiles.loc[profiles["cluster"].isin(selected_clusters)]
profile_columns = [
    "cluster", "descriptive_label", "customer_count", "age", "purchase_amount", "previous_purchases",
    "purchase_frequency_days", "review_rating",
]
st.dataframe(
    visible_profiles[profile_columns].rename(
        columns={
            "descriptive_label": "Measured profile label",
            "customer_count": "Customers",
            "purchase_amount": "Avg. purchase amount (USD)",
            "previous_purchases": "Avg. previous purchases",
            "purchase_frequency_days": "Avg. reported frequency (days)",
            "review_rating": "Avg. review rating",
        }
    ).round(2),
    use_container_width=True,
    hide_index=True,
)

st.subheader("Profile feature comparison")
if not visible_profiles.empty:
    comparison = visible_profiles.melt(
        id_vars=["cluster", "descriptive_label"],
        value_vars=[
            "age",
            "purchase_amount",
            "previous_purchases",
            "purchase_frequency_days",
            "review_rating",
        ],
        var_name="feature",
        value_name="average",
    )
    fig = px.bar(
        comparison,
        x="feature",
        y="average",
        color="descriptive_label",
        barmode="group",
        labels={"feature": "Profile feature", "average": "Cluster average",
                "descriptive_label": "Measured profile label"},
        hover_data={"cluster": True},
    )
    st.plotly_chart(fig, use_container_width=True)

st.subheader("Measured characteristics and recommendations to test")
for _, profile in visible_profiles.iterrows():
    with st.expander(
        f"{profile['descriptive_label']} · Cluster {int(profile['cluster'])} · "
        f"{int(profile['customer_count']):,} customers"
    ):
        st.write(f"**Measured characteristics:** {profile['measured_characteristics']}.")
        st.write(f"**Recommendation to test:** {profile['recommendation_to_test']}.")
        st.caption("These are differences from overall feature averages; they do not establish causes or future behaviour.")

st.subheader("PCA cluster projection")
visible_projection = result.projection.loc[
    result.projection["cluster"].isin(selected_clusters)
]
fig = px.scatter(
    visible_projection,
    x="pca_1",
    y="pca_2",
    color=visible_projection["cluster"].astype(str),
    labels={"pca_1": "Principal component 1", "pca_2": "Principal component 2", "color": "Cluster"},
    opacity=0.65,
    hover_data={"customer_id": False, "cluster": True},
)
st.plotly_chart(fig, use_container_width=True)

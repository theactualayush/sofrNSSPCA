"""
S1RFF Futures Driver-Contract Analysis - Streamlit Application
Complete PCA, Lead-Lag, and Granger Causality Analysis
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler
from scipy.stats import skew, kurtosis
from statsmodels.tsa.stattools import grangercausalitytests
import warnings
warnings.filterwarnings('ignore')


def load_data(uploaded_file):
    """
    Load data from uploaded CSV or Excel file
    """
    # Auto-detect file type and load
    if uploaded_file.name.endswith('.csv'):
        df = pd.read_csv(uploaded_file)
    elif uploaded_file.name.endswith(('.xlsx', '.xls')):
        df = pd.read_excel(uploaded_file)
    else:
        raise ValueError("File must be CSV or Excel format")
    
    # Convert Timestamp to datetime
    df['Timestamp'] = pd.to_datetime(df['Timestamp'])
    
    # Sort by timestamp
    df = df.sort_values('Timestamp').reset_index(drop=True)
    
    # Set Timestamp as index
    df.set_index('Timestamp', inplace=True)
    
    # Auto-detect contract columns (S1RFF*)
    contract_cols = [col for col in df.columns if col.startswith('S1RFF')]
    contract_cols = sorted(contract_cols)
    
    # Remove rows where all contract columns are NaN
    df_clean = df[contract_cols].dropna(how='all')

    # 🔥 FIX: convert all contract columns to numeric
    df_clean = df_clean.apply(pd.to_numeric, errors='coerce')
    print(df_clean.dtypes)

    return df_clean, contract_cols


def compute_returns(df, contract_cols):
    returns = df[contract_cols].diff()

    # Remove roll jumps (anything > 2 std dev is treated as a roll jump)
    cleaned_returns = returns.copy()

    for col in contract_cols:
        std = returns[col].std()
        # treat jumps > 2*std as roll
        cleaned_returns[col] = returns[col].where(returns[col].abs() < 2*std, np.nan)

    cleaned_returns = cleaned_returns.dropna()

    stats_summary = pd.DataFrame({
        'mean': cleaned_returns.mean(),
        'std': cleaned_returns.std(),
        'min': cleaned_returns.min(),
        'max': cleaned_returns.max(),
        'skew': cleaned_returns.apply(skew),
        'kurtosis': cleaned_returns.apply(kurtosis)
    })

    return cleaned_returns, stats_summary



def plot_correlation_heatmap(returns, contract_cols):
    """
    Compute and plot correlation matrix
    """
    corr_matrix = returns[contract_cols].corr()
    
    fig = go.Figure(data=go.Heatmap(
        z=corr_matrix.values,
        x=corr_matrix.columns,
        y=corr_matrix.index,
        colorscale='RdBu',
        zmid=0,
        text=corr_matrix.values.round(2),
        texttemplate='%{text}',
        textfont={"size": 10},
        colorbar=dict(title="Correlation")
    ))
    
    fig.update_layout(
        title="Returns Correlation Matrix",
        xaxis_title="Contract",
        yaxis_title="Contract",
        width=800,
        height=700
    )
    
    return corr_matrix, fig


def pca_analysis(returns, contract_cols):
    """
    Perform PCA on standardized returns
    """
    # Standardize returns
    scaler = StandardScaler()
    returns_scaled = scaler.fit_transform(returns[contract_cols].dropna())
    
    # Fit PCA
    pca = PCA()
    pca.fit(returns_scaled)
    
    # Extract results
    explained_var = pca.explained_variance_ratio_
    loadings = pd.DataFrame(
        pca.components_.T,
        columns=[f'PC{i+1}' for i in range(len(contract_cols))],
        index=contract_cols
    )
    
    # Identify dominant contracts for PC1, PC2, PC3
    pc1_dominant = loadings['PC1'].abs().idxmax()
    pc2_dominant = loadings['PC2'].abs().idxmax()
    pc3_dominant = loadings['PC3'].abs().idxmax()
    
    # Plot explained variance
    fig_var = go.Figure(data=[
        go.Bar(x=[f'PC{i+1}' for i in range(len(explained_var))],
               y=explained_var,
               marker_color='steelblue')
    ])
    fig_var.update_layout(
        title="PCA Explained Variance Ratio",
        xaxis_title="Principal Component",
        yaxis_title="Explained Variance Ratio",
        width=800,
        height=500
    )
    
    # Plot PC loadings
    fig_loadings = make_subplots(
        rows=3, cols=1,
        subplot_titles=("PC1 Loadings", "PC2 Loadings", "PC3 Loadings"),
        vertical_spacing=0.1
    )
    
    for i, pc in enumerate(['PC1', 'PC2', 'PC3'], 1):
        fig_loadings.add_trace(
            go.Bar(x=loadings.index, y=loadings[pc], name=pc,
                   marker_color=['red' if abs(x) == loadings[pc].abs().max() else 'steelblue' 
                                for x in loadings[pc]]),
            row=i, col=1
        )
    
    fig_loadings.update_layout(
        title="PCA Loadings (PC1-PC3)",
        height=900,
        width=900,
        showlegend=False
    )
    
    pca_results = {
        'explained_var': explained_var,
        'loadings': loadings,
        'pc1_dominant': pc1_dominant,
        'pc2_dominant': pc2_dominant,
        'pc3_dominant': pc3_dominant,
        'fig_var': fig_var,
        'fig_loadings': fig_loadings
    }
    
    return pca_results


def lead_lag_analysis(returns, contract_cols):
    """
    Perform lead-lag cross-correlation analysis
    """
    lags = [-3, -2, -1, 0, 1, 2, 3]
    results = []
    
    # For each pair of contracts
    for i, contract_a in enumerate(contract_cols):
        for j, contract_b in enumerate(contract_cols):
            if i != j:
                series_a = returns[contract_a].dropna()
                series_b = returns[contract_b].dropna()
                
                # Align series
                aligned = pd.concat([series_a, series_b], axis=1).dropna()
                if len(aligned) < 10:
                    continue
                
                correlations = []
                for lag in lags:
                    if lag < 0:
                        # A leads B (shift B forward)
                        corr = aligned[contract_a].corr(aligned[contract_b].shift(-lag))
                    elif lag > 0:
                        # B leads A (shift A forward)
                        corr = aligned[contract_a].shift(lag).corr(aligned[contract_b])
                    else:
                        corr = aligned[contract_a].corr(aligned[contract_b])
                    
                    correlations.append(corr)
                
                # Find best lag
                abs_corrs = [abs(c) for c in correlations]
                best_idx = np.argmax(abs_corrs)
                best_lag = lags[best_idx]
                best_corr = correlations[best_idx]
                
                results.append({
                    'Contract_A': contract_a,
                    'Contract_B': contract_b,
                    'Best_Lag': best_lag,
                    'Correlation': best_corr
                })
    
    results_df = pd.DataFrame(results)
    
    # Compute lead scores
    lead_scores = {}
    for contract in contract_cols:
        score = 0
        # When contract is A
        subset_a = results_df[results_df['Contract_A'] == contract]
        for _, row in subset_a.iterrows():
            if row['Best_Lag'] < 0:
                score += 1  # A leads
            elif row['Best_Lag'] > 0:
                score -= 1  # A lags
        
        lead_scores[contract] = score
    
    lead_scores_df = pd.DataFrame.from_dict(lead_scores, orient='index', columns=['Lead_Score'])
    lead_scores_df = lead_scores_df.sort_values('Lead_Score', ascending=False)
    
    # Create best-lag matrix
    lag_matrix = np.zeros((len(contract_cols), len(contract_cols)))
    for _, row in results_df.iterrows():
        i = contract_cols.index(row['Contract_A'])
        j = contract_cols.index(row['Contract_B'])
        lag_matrix[i, j] = row['Best_Lag']
    
    # Plot lead scores
    fig_scores = go.Figure(data=[
        go.Bar(x=lead_scores_df.index, y=lead_scores_df['Lead_Score'],
               marker_color=['green' if x > 0 else 'red' for x in lead_scores_df['Lead_Score']])
    ])
    fig_scores.update_layout(
        title="Lead-Lag Scores by Contract",
        xaxis_title="Contract",
        yaxis_title="Lead Score",
        width=800,
        height=500
    )
    
    # Plot lag matrix heatmap
    fig_heatmap = go.Figure(data=go.Heatmap(
        z=lag_matrix,
        x=contract_cols,
        y=contract_cols,
        colorscale='RdBu',
        zmid=0,
        text=lag_matrix.astype(int),
        texttemplate='%{text}',
        textfont={"size": 10},
        colorbar=dict(title="Best Lag")
    ))
    fig_heatmap.update_layout(
        title="Best Lag Matrix (Row leads Column at lag value)",
        xaxis_title="Contract B",
        yaxis_title="Contract A",
        width=800,
        height=700
    )
    
    return {
        'results_df': results_df,
        'lead_scores_df': lead_scores_df,
        'lag_matrix': lag_matrix,
        'fig_scores': fig_scores,
        'fig_heatmap': fig_heatmap
    }


def granger_analysis(returns, contract_cols, max_lag=3):
    """
    Perform Granger causality analysis
    """
    granger_results = []
    
    for contract_a in contract_cols:
        for contract_b in contract_cols:
            if contract_a != contract_b:
                # Prepare data
                data = returns[[contract_b, contract_a]].dropna()
                
                if len(data) < 20:
                    continue
                
                try:
                    # Run Granger test
                    test_result = grangercausalitytests(data, maxlag=max_lag, verbose=False)
                    
                    # Extract minimum p-value across lags
                    p_values = [test_result[lag][0]['ssr_ftest'][1] for lag in range(1, max_lag + 1)]
                    min_p_value = min(p_values)
                    best_lag = p_values.index(min_p_value) + 1
                    
                    granger_results.append({
                        'Cause': contract_a,
                        'Effect': contract_b,
                        'Min_P_Value': min_p_value,
                        'Best_Lag': best_lag,
                        'Significant': min_p_value < 0.05
                    })
                    
                except Exception as e:
                    continue
    
    granger_df = pd.DataFrame(granger_results)
    
    # Compute Granger dominance scores
    dominance_scores = {}
    for contract in contract_cols:
        # Count how many contracts this one Granger-causes
        causes = granger_df[(granger_df['Cause'] == contract) & (granger_df['Significant'])].shape[0]
        dominance_scores[contract] = causes
    
    dominance_df = pd.DataFrame.from_dict(dominance_scores, orient='index', columns=['Granger_Wins'])
    dominance_df = dominance_df.sort_values('Granger_Wins', ascending=False)
    
    # Plot Granger scores
    fig_granger = go.Figure(data=[
        go.Bar(x=dominance_df.index, y=dominance_df['Granger_Wins'],
               marker_color='darkgreen')
    ])
    fig_granger.update_layout(
        title="Granger Causality Wins by Contract",
        xaxis_title="Contract",
        yaxis_title="Number of Significant Causality Relationships",
        width=800,
        height=500
    )
    
    return {
        'granger_df': granger_df,
        'dominance_df': dominance_df,
        'fig_granger': fig_granger
    }


def final_scores(pca_results, lead_lag_results, granger_results, contract_cols):
    """
    Compute combined dominance scores
    """
    # Extract individual scores
    pca_scores = pca_results['loadings']['PC1'].abs()
    lead_scores = lead_lag_results['lead_scores_df']['Lead_Score']
    granger_scores = granger_results['dominance_df']['Granger_Wins']
    
    # Normalize to 0-1
    pca_norm = (pca_scores - pca_scores.min()) / (pca_scores.max() - pca_scores.min())
    lead_norm = (lead_scores - lead_scores.min()) / (lead_scores.max() - lead_scores.min())
    granger_norm = (granger_scores - granger_scores.min()) / (granger_scores.max() - granger_scores.min())
    
    # Combine into dataframe
    combined = pd.DataFrame({
        'PCA_Score': pca_norm,
        'LeadLag_Score': lead_norm,
        'Granger_Score': granger_norm
    })
    
    # Ensure all contracts are present
    for contract in contract_cols:
        if contract not in combined.index:
            combined.loc[contract] = 0.0
    
    combined = combined.reindex(contract_cols)
    combined = combined.fillna(0)
    
    # Compute total score
    combined['Total_Dominance'] = combined[['PCA_Score', 'LeadLag_Score', 'Granger_Score']].mean(axis=1)
    combined = combined.sort_values('Total_Dominance', ascending=False)
    
    # Identify driver
    driver_contract = combined.index[0]
    
    # Plot combined scores
    fig = go.Figure()
    
    fig.add_trace(go.Bar(
        x=combined.index,
        y=combined['PCA_Score'],
        name='PCA',
        marker_color='steelblue'
    ))
    
    fig.add_trace(go.Bar(
        x=combined.index,
        y=combined['LeadLag_Score'],
        name='Lead-Lag',
        marker_color='orange'
    ))
    
    fig.add_trace(go.Bar(
        x=combined.index,
        y=combined['Granger_Score'],
        name='Granger',
        marker_color='green'
    ))
    
    fig.add_trace(go.Scatter(
        x=combined.index,
        y=combined['Total_Dominance'],
        name='Total Dominance',
        mode='lines+markers',
        marker=dict(size=10, color='red'),
        line=dict(width=3, color='red'),
        yaxis='y2'
    ))
    
    fig.update_layout(
        title="Component Scores and Total Dominance",
        xaxis_title="Contract",
        yaxis_title="Component Score",
        yaxis2=dict(title="Total Dominance", overlaying='y', side='right'),
        barmode='group',
        width=1000,
        height=600,
        legend=dict(x=0.01, y=0.99)
    )
    
    return combined, driver_contract, fig


def generate_interpretation(pca_results, lead_lag_results, granger_results, combined_scores, driver_contract):
    """
    Generate automated interpretation text
    """
    interpretation = []
    
    interpretation.append("=" * 70)
    interpretation.append("DRIVER-CONTRACT ANALYSIS INTERPRETATION")
    interpretation.append("=" * 70)
    
    # PCA Section
    interpretation.append("\n1. PCA ANALYSIS:")
    interpretation.append(f"   • PC1 (Macro Factor) is dominated by {pca_results['pc1_dominant']}")
    interpretation.append(f"     - PC1 explains {pca_results['explained_var'][0]*100:.2f}% of total variance")
    interpretation.append(f"     - This contract has the strongest systematic movement")
    interpretation.append(f"   • PC2 is dominated by {pca_results['pc2_dominant']}")
    interpretation.append(f"     - PC2 explains {pca_results['explained_var'][1]*100:.2f}% of variance")
    interpretation.append(f"     - Represents second-order market factor (term structure/spread)")
    interpretation.append(f"   • PC3 is dominated by {pca_results['pc3_dominant']}")
    interpretation.append(f"     - PC3 explains {pca_results['explained_var'][2]*100:.2f}% of variance")
    interpretation.append(f"     - Captures higher-order term structure dynamics")
    
    # Lead-Lag Section
    interpretation.append("\n2. LEAD-LAG ANALYSIS:")
    lead_df = lead_lag_results['lead_scores_df']
    top_leader = lead_df.index[0]
    top_lagger = lead_df.index[-1]
    interpretation.append(f"   • Strongest leader: {top_leader} (score: {lead_df.loc[top_leader, 'Lead_Score']:.0f})")
    interpretation.append(f"     - Consistently moves before other contracts")
    interpretation.append(f"   • Strongest lagger: {top_lagger} (score: {lead_df.loc[top_lagger, 'Lead_Score']:.0f})")
    interpretation.append(f"     - Tends to follow other contracts' movements")
    
    # Granger Section
    interpretation.append("\n3. GRANGER CAUSALITY:")
    granger_dom = granger_results['dominance_df']
    top_granger = granger_dom.index[0]
    interpretation.append(f"   • Most predictive contract: {top_granger}")
    interpretation.append(f"     - Granger-causes {granger_dom.loc[top_granger, 'Granger_Wins']:.0f} other contracts (p < 0.05)")
    interpretation.append(f"     - Statistical evidence of predictive power")
    
    # Final Section
    interpretation.append("\n4. FINAL ASSESSMENT:")
    interpretation.append(f"   *** PRIMARY DRIVER: {driver_contract} ***")
    driver_scores = combined_scores.loc[driver_contract]
    interpretation.append(f"   • Total Dominance Score: {driver_scores['Total_Dominance']:.4f}")
    interpretation.append(f"   • Component Breakdown:")
    interpretation.append(f"     - PCA Score: {driver_scores['PCA_Score']:.4f}")
    interpretation.append(f"     - Lead-Lag Score: {driver_scores['LeadLag_Score']:.4f}")
    interpretation.append(f"     - Granger Score: {driver_scores['Granger_Score']:.4f}")
    
    interpretation.append("\n5. WHY THIS CONTRACT IS THE DRIVER:")
    reasons = []
    if driver_scores['PCA_Score'] > 0.7:
        reasons.append("High PCA loading indicates strong systematic importance")
    if driver_scores['LeadLag_Score'] > 0.7:
        reasons.append("Consistently leads other contracts in time")
    if driver_scores['Granger_Score'] > 0.7:
        reasons.append("Statistically significant predictive power via Granger tests")
    
    for reason in reasons:
        interpretation.append(f"   • {reason}")
    
    interpretation.append("\n" + "=" * 70)
    
    return "\n".join(interpretation)


# ==============================================================================
# STREAMLIT APP
# ==============================================================================

st.set_page_config(page_title="S1RFF Driver Analysis", layout="wide")

st.title("🔍 S1RFF Futures Driver-Contract Analysis")
st.markdown("""
Upload your S1RFF dataset to perform complete analysis:
- **PCA Analysis**: Identify systematic factors
- **Lead-Lag Analysis**: Determine temporal relationships
- **Granger Causality**: Test predictive relationships
- **Combined Scoring**: Identify the primary driver contract
""")

uploaded_file = st.file_uploader("Upload CSV or Excel file", type=['csv', 'xlsx', 'xls'])

if uploaded_file is not None:
    try:
        # Load data
        with st.spinner("Loading and preprocessing data..."):
            df, contract_cols = load_data(uploaded_file)
        
        st.success(f"✅ Successfully loaded {len(contract_cols)} contracts with {len(df)} observations")
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Number of Contracts", len(contract_cols))
        with col2:
            st.metric("Total Observations", len(df))
        with col3:
            st.metric("Date Range", f"{(df.index.max() - df.index.min()).days} days")

        st.subheader("🔍 Deep Data Diagnostics")

        st.write("Min/Max per column (actual values):")
        st.write(df.describe().T[['min','max']])

        st.write("Global min:", df.stack().min())
        st.write("Global max:", df.stack().max())

        st.write("Top 10 most negative values:")
        st.dataframe(df.stack().nsmallest(10))

        st.write("Top 10 most positive values:")
        st.dataframe(df.stack().nlargest(10))

        st.write("Check for infinities:")
        st.write((np.isinf(df)).sum())

        st.write("Check for extreme absolute values:")
        st.write(df.abs().max().sort_values(ascending=False).head(10))

        st.write("Rows where absolute value > 100:")
        st.write(df[(df.abs() > 100).any(axis=1)])
        
        # Show contract names
        with st.expander("📋 Detected Contracts"):
            st.write(contract_cols)
        
        # Compute returns
        with st.spinner("Computing returns..."):
            returns, stats_summary = compute_returns(df, contract_cols)
        
        # Summary Statistics
        st.header("📊 Summary Statistics (Returns)")
        st.dataframe(stats_summary.round(6), use_container_width=True)
        
        # Correlation Analysis
        st.header("🔗 Correlation Analysis")
        with st.spinner("Computing correlation matrix..."):
            corr_matrix, fig_corr = plot_correlation_heatmap(returns, contract_cols)
        st.plotly_chart(fig_corr, use_container_width=True)
        
        # PCA Analysis
        st.header("📈 Principal Component Analysis (PCA)")
        with st.spinner("Running PCA..."):
            pca_results = pca_analysis(returns, contract_cols)
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("PC1 Dominant Contract", pca_results['pc1_dominant'])
            st.info(f"PC1 explains {pca_results['explained_var'][0]*100:.2f}% of variance")
        with col2:
            st.metric("PC2 Dominant Contract", pca_results['pc2_dominant'])
            st.info(f"PC2 explains {pca_results['explained_var'][1]*100:.2f}% of variance")
        with col3:
            st.metric("PC3 Dominant Contract", pca_results['pc3_dominant'])
            st.info(f"PC3 explains {pca_results['explained_var'][2]*100:.2f}% of variance")
        
        st.plotly_chart(pca_results['fig_var'], use_container_width=True)
        st.plotly_chart(pca_results['fig_loadings'], use_container_width=True)
        
        with st.expander("📊 View PCA Loadings Table"):
            st.dataframe(pca_results['loadings'][['PC1', 'PC2', 'PC3']].round(4), use_container_width=True)
        
        # Lead-Lag Analysis
        st.header("⏱️ Lead-Lag Cross-Correlation Analysis")
        with st.spinner("Computing lead-lag relationships..."):
            lead_lag_results = lead_lag_analysis(returns, contract_cols)
        
        st.subheader("Lead-Lag Scores")
        st.info("Positive scores indicate leading behavior, negative scores indicate lagging")
        
        col1, col2 = st.columns([1, 1])
        with col1:
            st.plotly_chart(lead_lag_results['fig_scores'], use_container_width=True)
        with col2:
            st.dataframe(lead_lag_results['lead_scores_df'], use_container_width=True)
        
        st.subheader("Best Lag Heatmap")
        st.plotly_chart(lead_lag_results['fig_heatmap'], use_container_width=True)
        
        # Granger Causality
        st.header("📉 Granger Causality Analysis")
        with st.spinner("Running Granger causality tests... (this may take a while)"):
            granger_results = granger_analysis(returns, contract_cols)
        
        st.subheader("Granger Dominance Scores")
        st.info("Number of contracts that each contract significantly Granger-causes (p < 0.05)")
        
        col1, col2 = st.columns([2, 1])
        with col1:
            st.plotly_chart(granger_results['fig_granger'], use_container_width=True)
        with col2:
            st.dataframe(granger_results['dominance_df'], use_container_width=True)
        
        with st.expander("📋 View All Granger Causality Results"):
            significant_only = st.checkbox("Show only significant relationships (p < 0.05)")
            if significant_only:
                display_df = granger_results['granger_df'][granger_results['granger_df']['Significant']]
            else:
                display_df = granger_results['granger_df']
            st.dataframe(display_df.round(4), use_container_width=True)
        
        # Combined Dominance Score
        st.header("🏆 Combined Dominance Score")
        with st.spinner("Computing final scores..."):
            combined_scores, driver_contract, fig_combined = final_scores(
                pca_results, lead_lag_results, granger_results, contract_cols
            )
        
        st.success(f"🎯 **PRIMARY DRIVER CONTRACT: {driver_contract}**")
        st.metric("Total Dominance Score", f"{combined_scores.loc[driver_contract, 'Total_Dominance']:.4f}")
        
        st.plotly_chart(fig_combined, use_container_width=True)
        
        st.subheader("Detailed Scores Table")
        st.dataframe(combined_scores.round(4), use_container_width=True)
        
        # Interpretation
        st.header("📝 Analysis Interpretation")
        with st.spinner("Generating interpretation..."):
            interpretation = generate_interpretation(
                pca_results, lead_lag_results, granger_results, 
                combined_scores, driver_contract
            )
        
        st.code(interpretation, language="text")
        
        # Download results
        st.header("💾 Download Results")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            csv_combined = combined_scores.to_csv()
            st.download_button(
                label="Download Combined Scores (CSV)",
                data=csv_combined,
                file_name="combined_scores.csv",
                mime="text/csv"
            )
        
        with col2:
            csv_lead_lag = lead_lag_results['lead_scores_df'].to_csv()
            st.download_button(
                label="Download Lead-Lag Scores (CSV)",
                data=csv_lead_lag,
                file_name="lead_lag_scores.csv",
                mime="text/csv"
            )
        
        with col3:
            csv_granger = granger_results['dominance_df'].to_csv()
            st.download_button(
                label="Download Granger Scores (CSV)",
                data=csv_granger,
                file_name="granger_scores.csv",
                mime="text/csv"
            )
        
        st.balloons()
        
    except Exception as e:
        st.error(f"❌ An error occurred: {str(e)}")
        st.exception(e)

else:
    st.info("👆 Please upload a CSV or Excel file to begin the analysis")
    
    st.markdown("""
    ### Expected Data Format:
    - One column named `Timestamp` (datetime format)
    - Multiple columns named `S1RFF1`, `S1RFF2`, ..., `S1RFF12` (or any number)
    - Each row represents a time observation
    - Missing values are handled automatically
    
    ### Analysis Components:
    1. **Summary Statistics**: Mean, std, min, max, skewness, kurtosis
    2. **Correlation Matrix**: Pairwise correlations between contracts
    3. **PCA**: Principal components and loadings analysis
    4. **Lead-Lag**: Cross-correlation at different time lags
    5. **Granger Causality**: Statistical tests for predictive relationships
    6. **Combined Score**: Normalized weighted average of all metrics
    """)
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import warnings

def load_and_prep_data(filepath, algorithm_name, failure_col_name):
    """
    Loads a single WFC performance CSV, standardizes the column names,
    and adds metadata.
    """
    try:
        df = pd.read_csv(filepath)
    except FileNotFoundError:
        print(f"Warning: File not found at {filepath}. Skipping.")
        return pd.DataFrame()
    except Exception as e:
        print(f"Error loading {filepath}: {e}")
        return pd.DataFrame()
        
    if failure_col_name in df.columns:
        df = df.rename(columns={failure_col_name: 'failure_count'})
    else:
        print(f"Warning: Expected failure column '{failure_col_name}' not in {filepath}")
        return pd.DataFrame()

    df['algorithm_variant'] = algorithm_name
    df['has_failed'] = df['failure_count'] > 0
    
    required_cols = ['run_id', 'completion_time_s', 'total_decisions', 
                     'failure_count', 'algorithm_variant', 'has_failed']
    
    missing_cols = [col for col in required_cols if col not in df.columns]
    if missing_cols:
        print(f"Warning: {filepath} is missing required columns: {missing_cols}")
        return pd.DataFrame()

    return df[required_cols]

def generate_table_1(master_df):
    """
    Generates Table I: Aggregated Performance Metrics.
    """
    if master_df.empty:
        return pd.DataFrame(), pd.DataFrame()

    agg_time = {
        'mean': ('completion_time_s', 'mean'),
        'median': ('completion_time_s', 'median'),
        'std_dev': ('completion_time_s', 'std'),
        'min': ('completion_time_s', 'min'),
        'max': ('completion_time_s', 'max'),
    }
    agg_decisions = {
        'mean': ('total_decisions', 'mean'),
        'median': ('total_decisions', 'median'),
        'max': ('total_decisions', 'max'),
    }
    agg_failures = {
        'mean': ('failure_count', 'mean'),
        'median': ('failure_count', 'median'),
        'max': ('failure_count', 'max'),
        '% runs > 0': ('has_failed', lambda x: x.mean() * 100),
    }

    grouped = master_df.groupby('algorithm_variant')
    
    df_time = grouped.agg(**agg_time).T
    df_decisions = grouped.agg(**agg_decisions).T
    df_failures = grouped.agg(**agg_failures).T
    
    df_table_1 = pd.concat([df_time, df_decisions, df_failures])
    df_table_1.index.name = 'Metric'
    
    col_order = ['Standard-BT', 'Standard-GR', 'Graph-BT', 'Graph-GR', 'Hybrid-Local']
    col_order_present = [col for col in col_order if col in df_table_1.columns]
    df_table_1 = df_table_1[col_order_present]

    return df_table_1

def generate_table_2(master_df):
    """
    Generates Table II: Comparative Analysis of Failure-Handling Cost.
    """
    if master_df.empty:
        return pd.DataFrame()
        
    grouped = master_df.groupby(['algorithm_variant', 'has_failed'])
    stats = grouped[['completion_time_s', 'total_decisions']].mean()
    df_table_2 = stats.unstack(level='has_failed')
    
    df_table_2.columns = [f"{col}_{'0_Failures' if not status else 'gt0_Failures'}" 
                            for col, status in df_table_2.columns]
    
    time_penalty = (
        (df_table_2['completion_time_s_gt0_Failures'] / 
         df_table_2['completion_time_s_0_Failures']) - 1
    ) * 100
    
    decision_penalty = (
        (df_table_2['total_decisions_gt0_Failures'] / 
         df_table_2['total_decisions_0_Failures']) - 1
    ) * 100
    
    df_penalties = pd.DataFrame({
        'Time Penalty (%)': time_penalty,
        'Decision Penalty (%)': decision_penalty
    })

    df_penalties = df_penalties.sort_values(by='Time Penalty (%)', ascending=False)
    
    return df_penalties

def generate_table_3(master_df):
    """
    Generates Table III: Profile of Worst-Case Scenarios.
    """
    if master_df.empty:
        return pd.DataFrame()
        
    worst_runs_idx = master_df.groupby('algorithm_variant')['completion_time_s'].idxmax()
    df_table_3 = master_df.loc[worst_runs_idx]
    
    df_table_3 = df_table_3.set_index('algorithm_variant')
    df_table_3 = df_table_3.sort_values(by='completion_time_s', ascending=False)
    
    return df_table_3[['run_id', 'completion_time_s', 'failure_count', 'total_decisions']]

def set_plot_style():
    """
    Sets a professional, consistent style for all plots,
    aligned with technical paper (e.g., IEEE) standards.
    """
    sns.set_theme(
        style="whitegrid", 
        palette="colorblind",
        rc={
            # --- Font Sizes ---
            'axes.titlesize': 24,        # <<< MODIFIED
            'axes.labelsize': 22,        # <<< MODIFIED
            'xtick.labelsize': 18,       # <<< MODIFIED
            'ytick.labelsize': 18,       # <<< MODIFIED
            'legend.fontsize': 22,       # <<< MODIFIED
            
            # --- Font Weights ---
            'axes.labelweight': 'bold',  # Keep axis labels bold
            'axes.titleweight': 'bold',  # Keep title bold
            
            # --- Figure & Grid ---
            'figure.dpi': 150,
            'figure.facecolor': 'white',
            'axes.edgecolor': '0.3',
            'grid.color': '0.8',
            'grid.linestyle': '--',
            'xtick.color': '0.3',
            'ytick.color': '0.3',
        }
    )

def plot_visualization_1(master_df):
    """
    Plots Figure 1: Comparative Performance Distributions (Violin Plot).
    """
    if master_df.empty:
        return
        
    plt.figure(figsize=(12, 7))
    
    order = master_df.groupby('algorithm_variant')['completion_time_s'].median().sort_values().index
    
    sns.violinplot(
        data=master_df,
        x='algorithm_variant',
        y='completion_time_s',
        order=order,
        inner='quartile',
        linewidth=1.5
    )
    
    # New title, fontsize is now controlled by set_plot_style
    plt.title('Completion Time Distribution by WFC Variant')
    plt.ylabel('Completion Time (seconds)')
    plt.xlabel('Algorithm Variant')
    plt.xticks(rotation=10)
    plt.tight_layout()
    plt.show()

def plot_visualization_2(df_table_2):
    """
    Plots Figure 2: The Cost of Contradiction (Grouped Bar Chart).
    """
    if df_table_2.empty:
        return

    df_melted = df_table_2.reset_index().melt('algorithm_variant', var_name='Penalty Type', value_name='Penalty (%)')
    
    plt.figure(figsize=(12, 7))
    
    ax = sns.barplot(
        data=df_melted,
        x='algorithm_variant',
        y='Penalty (%)',
        hue='Penalty Type'
    )
    
    # New title
    plt.title('Relative Performance Penalty of Contradiction Events by Variant')
    plt.ylabel('Penalty (vs. 0-Failure Run)')
    plt.xlabel('Algorithm Variant')
    plt.xticks(rotation=10)
    
    for p in ax.patches:
        height = p.get_height()
        if height > 0.1:
            ax.annotate(f'{height:.1f}%',
                        (p.get_x() + p.get_width() / 2., height),
                        ha='center', va='center',
                        xytext=(0, 5),
                        textcoords='offset points',
                        fontsize=18,         # <<< MODIFIED
                        weight='bold')
    
    plt.tight_layout()
    plt.show()

def plot_visualizations_3_4_5(master_df):
    """
    Plots Figures 3 & 4: Failure Correlation Scatter Plots.
    """
    if master_df.empty:
        return

    # --- Plot 3: Failure Count vs. Completion Time ---
    df_bt_hybrid = master_df[
        master_df['algorithm_variant'].isin(['Standard-BT', 'Graph-BT', 'Hybrid-Local'])
    ]
    
    if not df_bt_hybrid.empty:
        g = sns.lmplot(
            data=df_bt_hybrid,
            x='failure_count',
            y='completion_time_s',
            hue='algorithm_variant',
            height=6,
            aspect=1.5,
            scatter_kws={'alpha':0.6},
            line_kws={'lw': 2.5}
        )
        # <<< MODIFIED: Shorter title, removed newline/y=, increased size
        g.fig.suptitle('Failure Count vs. Completion Time (BT/Hybrid Variants)', fontsize=26) 
        plt.xlabel('Failure Count (Backtracks / Local Resets)')
        plt.ylabel('Completion Time (seconds)')
        plt.xscale('log')
        plt.xlim(left=0.8)
        # plt.tight_layout() # <<< MODIFIED: Removed to prevent title cutoff
        plt.show()
    else:
        print("Skipping plot 3: No data for 'Standard-BT', 'Graph-BT', or 'Hybrid-Local'.")


    # --- Plot 4: Failure Count vs. Total Decisions ---
    df_gr_hybrid = master_df[
        master_df['algorithm_variant'].isin(['Standard-GR', 'Graph-GR', 'Hybrid-Local'])
    ]
    
    if not df_gr_hybrid.empty:
        g = sns.lmplot(
            data=df_gr_hybrid,
            x='failure_count',
            y='total_decisions',
            hue='algorithm_variant',
            height=6,
            aspect=1.5,
            scatter_kws={'alpha':0.6},
            line_kws={'lw': 2.5}
        )
        # <<< MODIFIED: Shorter title, removed newline/y=, increased size
        g.fig.suptitle('Failure Count vs. Total Decisions (GR/Hybrid Variants)', fontsize=26) 
        plt.xlabel('Failure Count (Global Resets / Local Resets)')
        plt.ylabel('Total Decisions')
        
        max_resets = df_gr_hybrid['failure_count'].max()
        if pd.notna(max_resets) and max_resets > 0:
            if max_resets < 20:
                plt.xticks(ticks=range(0, int(max_resets) + 1))
                
        # plt.tight_layout() # <<< MODIFIED: Removed to prevent title cutoff
        plt.show()
    else:
        print("Skipping plot 4: No data for 'Standard-GR', 'Graph-GR', or 'Hybrid-Local'.")


def plot_visualization_6(master_df):
    """
    Plots Figure 5: Outlier and Volatility Comparison (Boxenplot + Stripplot).
    """
    if master_df.empty:
        return
        
    plt.figure(figsize=(12, 8))
    
    order = master_df.groupby('algorithm_variant')['completion_time_s'].median().sort_values().index

    sns.boxenplot(
        data=master_df,
        x='algorithm_variant',
        y='completion_time_s',
        order=order,
        palette='pastel',
        showfliers=False
    )
    
    sns.stripplot(
        data=master_df,
        x='algorithm_variant',
        y='completion_time_s',
        order=order,
        jitter=0.2,
        alpha=0.4,
        size=3.5,
        color='0.3'
    )
    
    # New title
    plt.title('Comparison of Completion Time Volatility by Variant')
    plt.ylabel('Completion Time (seconds)')
    plt.xlabel('Algorithm Variant')
    plt.xticks(rotation=10)
    plt.tight_layout()
    plt.show()

def main():
    """
    Main execution function to run the complete analysis pipeline.
    """
    warnings.filterwarnings('ignore', category=FutureWarning)
    warnings.filterwarnings('ignore', category=UserWarning)

    # --- 1. Load and Process Data ---
    data_files = {
        'Standard-BT': ('wfc_StandardWithBacktracking(Perf).csv', 'total_backtracks'),
        'Standard-GR': ('wfc_StandardWithGlobalReset(Perf).csv', 'contradiction_count'),
        'Graph-BT': ('wfc_GraphBasedWithBacktracking(Perf).csv', 'total_backtracks'),
        'Graph-GR': ('wfc_GraphBasedWithGlobalReset(Perf).csv', 'contradiction_count'),
        'Hybrid-Local': ('wfc_Hybrid(GraphBasedWithLocalReset)(Perf).csv', 'total_local_resets'),
    }
    
    dataframes = []
    for name, (file, fail_col) in data_files.items():
        df = load_and_prep_data(file, name, fail_col)
        if not df.empty:
            dataframes.append(df)
            
    if not dataframes:
        print("Error: No data files were successfully loaded. Exiting.")
        return

    master_df = pd.concat(dataframes, ignore_index=True)
    print(f"Successfully loaded and merged data from {len(dataframes)} files.")
    print(f"Total runs analyzed: {len(master_df)}\n")

    # --- 2. Generate and Print Analytical Tables ---
    
    # New table headings
    print("--- Table I: Aggregated Performance Metrics for WFC Variants ---")
    df_table_1 = generate_table_1(master_df)
    if not df_table_1.empty:
        with pd.option_context('display.float_format', '{:,.2f}'.format):
            print(df_table_1.to_markdown(floatfmt=",.2f"))
    print("\n" + "="*80 + "\n")

    print("--- Table II: Performance Penalty of Contradiction Events ---")
    df_table_2 = generate_table_2(master_df)
    if not df_table_2.empty:
        with pd.option_context('display.float_format', '{:,.4f}'.format):
            print(df_table_2.to_markdown(floatfmt=",.4f"))
    print("\n" + "="*80 + "\n")

    print("--- Table III: Worst-Case Scenario Analysis by Completion Time ---")
    df_table_3 = generate_table_3(master_df)
    if not df_table_3.empty:
        with pd.option_context('display.float_format', '{:,.4f}'.format):
            print(df_table_3.to_markdown(floatfmt=",.4f"))
    print("\n" + "="*80 + "\n")

    # --- 3. Generate Visualizations ---
    print("Generating figures... Plots will open in separate windows.")
    
    set_plot_style()
    
    # Renamed docstrings for clarity
    # (e.g., plot_visualization_1 -> Plots Figure 1)
    plot_visualization_1(master_df.copy())
    plot_visualization_2(df_table_2.copy())
    plot_visualizations_3_4_5(master_df.copy())
    plot_visualization_6(master_df.copy())

if __name__ == "__main__":
    main()
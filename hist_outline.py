from obspy import *
from obspy.signal.cross_correlation import correlation_detector
import pandas as pd
import matplotlib.pyplot as plt
from obspy.clients.fdsn import Client
import matplotlib.dates as mdates
import numpy as np
import datetime
import seaborn as sns
import calendar
import argparse


def interevent_spacing(df1, df2, label1="Correlation", label2="STA/LTA Picker"):
    """
    Plots the monthly distribution of interevent spacing for two DataFrames on the same plot.
    """
    df1 = df1.copy()
    df2 = df2.copy()

    # Ensure onset and interevent_time are properly formatted
    for df in [df1, df2]:
        df['onset'] = pd.to_datetime(df['onset'])
        df['month'] = df['onset'].dt.month
        if 'interevent_time' in df.columns:
            df['interevent_time'] = pd.to_timedelta(df['interevent_time'])

    # Find the unique months present across both datasets
    months1 = df1['month'].dropna().unique()
    months2 = df2['month'].dropna().unique()
    
    unique_months = sorted(list(set(months1) | set(months2)))
    num_months = len(unique_months)

    if num_months == 0:
        print("No valid months found in either DataFrame.")
        return None, None
    
    
    fig, axes = plt.subplots(num_months, figsize=(10, 4 * num_months), squeeze=False)
    colors = sns.color_palette("Set2", 2)
    df1_mean = []
    df2_mean = []
    
    for i, month in enumerate(unique_months):
        ax = axes[i, 0]
        
        # Subset and plot df1
        m_df1 = df1[df1['month'] == month]
        if not m_df1.empty and 'interevent_time' in m_df1.columns:
            t1 = m_df1['interevent_time'].dt.total_seconds() / 60.0
            t1_clean = t1[np.isfinite(t1)]
            df1_mean.append(t1_clean.mean())
            if not t1_clean.empty:
                sns.kdeplot(t1_clean, color=colors[0], ax=ax, label=f"{label1} (avg: {t1_clean.mean():.2f}m)", fill=True, alpha=0.3)
                ax.axvline(t1_clean.mean(), color=colors[0], linestyle='--')
        # Subset and plot df2
        m_df2 = df2[df2['month'] == month]
        if not m_df2.empty and 'interevent_time' in m_df2.columns:
            t2 = m_df2['interevent_time'].dt.total_seconds() / 60.0
            t2_clean = t2[np.isfinite(t2)]
            df2_mean.append(t2_clean.mean())
            if not t2_clean.empty:
                sns.kdeplot(t2_clean, color=colors[1], ax=ax, label=f"{label2} (avg: {t2_clean.mean():.2f}m)", fill=True, alpha=0.3)
                ax.axvline(t2_clean.mean(), color=colors[1], linestyle='--')
        
        month_name = calendar.month_name[int(month)] if month in range(1, 13) else f"Month {month}"
        ax.set_title(f"Interevent Spacing: {month_name}")
        ax.set_xlim(0, 30)
        ax.set_ylim(0, 0.25)
        ax.legend()
        ax.set_yticks([])
        #df1_mean.plot()
        if i < num_months - 1:
            ax.set_xlabel('')
            ax.set_xticklabels([])
    
    fig.supxlabel('Time in Minutes')
    fig.supylabel('Density')
    fig.suptitle("Interevent Spacing Comparison by Month", y=1.02)
    fig.tight_layout()
    plt.show()

    fig,ax = plt.subplots()
    #months = list(calendar.month_abbr[1:])
    for i, avgs in enumerate(df1_mean):
        
        if i==0:
            ax.scatter(unique_months[i], avgs, label = 'correlation', color = 'blue')
            ax.scatter(unique_months[i], df2_mean[i], label = 'Picker', color = 'red')
            
        else:
            ax.scatter(unique_months[i], avgs, color = 'blue')
            ax.scatter(unique_months[i], df2_mean[i], color = 'red')
        ax.legend()
        
        #ax.set_xticks(ticks=unique_months, labels=months) #Still need to get the labels working
    ax.set_ylabel('Average Monthly Interevent Spacing (minutes)')
    fig.suptitle(f"Average Interevent Spacing for {df1['onset'].iloc[0].year}")
    plt.show()
    return df1_mean, df2_mean

def stat_plotter(correlation, trigger, template_number):
    
    #Definitions
    df = correlation
    correlation_label = 'Correlation'
    COLOR_df = 'blue'
    df1 = trigger
    COLOR_df1 = 'red'
    trigger_label = 'STA/LTA Triggers'
    template_id = template_number
    formated_date = 'mixed'
    df['onset'] = pd.to_datetime(df['onset'], format = formated_date)
    df1['onset'] = pd.to_datetime(df1['onset'])
    df['interevent_time'] = pd.to_timedelta(df['interevent_time'])
    df1['interevent_time'] = pd.to_timedelta(df1['interevent_time'])
    df['local'] = pd.to_datetime(df['local'], format = formated_date)
    df1['local'] = pd.to_datetime(df1['local'], format = formated_date)
    #Calculate rolling averages
    df_rolling = df[['onset', 'interevent_time']].set_index('onset')
    df_rolling['interevent_time'] = df_rolling['interevent_time'].dt.total_seconds()/60
    
    df1_rolling = df1[['onset', 'interevent_time']].set_index('onset')
    df1_rolling['interevent_time'] = df1_rolling['interevent_time'].dt.total_seconds()/60
    
    rolling_avg_df = df_rolling.rolling('600s').mean()
    rolling_avg_df1 = df1_rolling.rolling('600s').mean()
    #Calculate hourly/daily metrics
    hourly_counts = df.groupby(df['local'].dt.hour).size() #in local time
    hour_utc = df.groupby(df['onset'].dt.hour).size() #UTC
    daily_counts = df.groupby(df['local'].dt.date).size() #in local time
    daily_utc = df.groupby(df['onset'].dt.date).size()

    #making 2x2 subplots
    fig, axs = plt.subplots(2,2, figsize = (10,8))
    
    fig.suptitle(f'Stats Plot Comparing STA/LTA Picker and Correlation with Template # {template_number+1}', fontsize=16, fontweight='bold')
    
    #Plot hourly variation of signal detection
    axs[0,0].scatter(df['hour_local'].unique(), hourly_counts, label = f'{correlation_label}', color = COLOR_df, marker='o', linestyle='-') #local time
    axs[0,0].set_xlabel('Hours in Local Time (UTC+13)')
    axs[0,0].set_ylabel('Number of Triggers')

    axs[0,0].scatter(df1['hour_local'].unique(), df1.groupby(df1['local'].dt.hour).size(), color = COLOR_df1, label = f'{trigger_label}',  marker='o', linestyle='-') #local time
    axs[0,0].set_title('Triggers Grouped by Time of Day correlation vs sta/lta Picker')

    #ax.scatter(pd.to_datetime(df['onset']).dt.date.unique(), daily_utc)
    axs[0,1].scatter(pd.to_datetime(df['onset']).dt.date.unique(), daily_utc/(24), color = COLOR_df,  marker='o', linestyle='-') #pick per hour
    axs[0,1].scatter(pd.to_datetime(df1['onset']).dt.date.unique(), df1.groupby(df1['onset'].dt.date).size()/24, color = COLOR_df1,  marker='o', linestyle='-')
    axs[0,1].xaxis.set_major_formatter(mdates.DateFormatter('%m-%d'))
    axs[0,1].set_xlabel('Days in UTC Time')
    #ax.set_ylim(5,15)
    axs[0,1].set_title("Average Number of Events per Hour")
    axs[0,1].set_ylabel('Number of Triggers per Hour')

    #HISTOGRAM STUFF
    data1 = df[(df['interevent_time'].dt.total_seconds() > 120) & 
    (df['interevent_time'].dt.total_seconds() < 60*20)]
    
    data2 = df1[(df1['interevent_time'].dt.total_seconds() > 120) & 
    (df1['interevent_time'].dt.total_seconds() < 60*20)]
    
    data1 = data1['interevent_time'].dt.total_seconds() / 60
    data2 = data2['interevent_time'].dt.total_seconds() / 60
    
    min_val = min(data1.min(), data2.min())
    max_val = max(data1.max(), data2.max())

    avg_val1 = np.mean(data1)
    avg_val2 = np.mean(data2)
    # 2. Generate 30 equally spaced bins spanning the total range
    shared_bins = np.linspace(min_val, max_val, 31)  # 31 edges create 30 bins
    print(shared_bins)
    # 3. Plot both using the exact same bins
    axs[1,0].hist([data1, data2], bins=shared_bins, edgecolor='black', 
              color=['blue', 'red'], alpha=0.7)
    #axs[1,0].set_xlim([0,60])
    
    axs[1, 0].axvline(avg_val1, color = COLOR_df, linestyle='dashed', linewidth=2, label=f'Correlation: {avg_val1:.2f} min')
    axs[1, 0].axvline(avg_val2, color = COLOR_df1, linestyle='dashed', linewidth=2, label=f'STA/LTA Picker: {avg_val2:.2f} min')

    axs[1,0].set_xlabel('Time in Minutes')
    axs[1,0].set_title("Interevent Spacing")
    axs[1,0].set_ylabel('Occurances')
    axs[1,0].set_yticks([])
    axs[1,0].legend()
    
    #rolling_avg_df.plot(ax=axs[1,1], color = 'blue', legend=False)
    rolling_avg_df.rolling(window=5, min_periods=1).mean().plot(
    ax=axs[1, 1], color='blue', legend=False)
    rolling_avg_df1.rolling(window=5, min_periods=1).mean().plot(
    ax=axs[1, 1], color='red', legend=False)
    #rolling_avg_df1.plot(ax=axs[1,1], color = 'red', legend=False)
    

    axs[1,1].set_ylabel('Rolling average of interevent time (min)')
    axs[1,1].set_title('10 min rolling Average Comparing STA/LTA Picker and Correlator')
    
    fig.legend(['Correlation', 'STA/LTA Trigger'], loc = 'center right')
    fig.tight_layout()

    plt.subplots_adjust(wspace=0.5, hspace=0.5)
    plt.show()
    
    
    return fig, axs

def just_the_times(correlation, trigger):

    df = correlation.copy()
    df1 = trigger.copy()

    df['onset'] = pd.to_datetime(df['onset'])
    df1['onset'] = pd.to_datetime(df1['onset'])

    # Sort both datasets to ensure correctness of merge_asof
    df = df.sort_values('onset').reset_index(drop=True)
    df1 = df1.sort_values('onset').reset_index(drop=True)

    # Keep a copy of the onset column in df to calculate differences
    df['onset_corr'] = df['onset']

    # 1. Tolerant merge to find actual agreements (within 1 minute)
    matched = pd.merge_asof(
        df1,
        df,
        on='onset',
        direction='nearest',
        tolerance=pd.Timedelta(minutes=1)
    )
    # 2. Unconstrained merge to calculate nearest distance for EVERYTHING (including disagreements)
    unconstrained_matched = pd.merge_asof(
        df1,
        df[['onset', 'onset_corr']],
        on='onset',
        direction='nearest'
    )
    # Add the differences to our main matched DataFrame
    matched['onset_difference'] = np.abs((unconstrained_matched['onset'] - unconstrained_matched['onset_corr']).dt.total_seconds())

    # Split into agreements and disagreements
    agreements = matched[matched['similarity'].notna()].copy()
    disagreements = matched[matched['similarity'].isna()].copy()

    print(f"Agreements (Matches): {len(agreements)}, Disagreements (Unmatched): {len(disagreements)}, Percent of Agreement {(len(agreements)/(len(agreements)+len(disagreements)) * 100):.2f}")
    return None
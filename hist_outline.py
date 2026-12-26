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


def interevent_spacing(df):
    '''
    Definition for plotting a histogram of interevent spacing. 
    Option to group by month. 
    '''
    
    num_months = int(df['month'].nunique())
    #filt_min = filtered_df['interevent_time'].dt.total_seconds()/60
    print(f'there are {num_months} months')
    fig, ax = plt.subplots(num_months+1, figsize=(10, 8))
    #bins = 80
    for i , month in enumerate(df['month'].unique(), start = 0):
        #month = trigger_df[trigger_df.index.month == month]
        #interevent_spacing = trigger_df['interevent_time'].dt.total_seconds()/60
        data = df[df['onset'].dt.month == month][['interevent_time']]
        print(month)
        data.dropna()
        a = data['interevent_time'].dt.total_seconds()/60
        clean_a = a[np.isfinite(a)]
        filt_min = round(data.mean(),2)
        color = sns.color_palette()
        #print(data), print(type(data))
        #monthly_triggers = trigger_df.groupby(trigger_df['onset'].dt.to_period('M'))['interevent_time']
        bins = np.histogram_bin_edges(clean_a, bins="auto")
        #print(bins)
        #ax.scatter(pd.to_datetime(df['onset']).dt.date.unique(), daily_utc)
        ax[i].hist(a, bins = bins, edgecolor = 'black', label = f'trigger counts for month {month}', color = color[i])
        ax[i].axvline(x = filt_min.iloc[0].total_seconds()/60, color = 'black', linestyle = '--', linewidth = 2, label = f'{round(filt_min.iloc[0].total_seconds()/60,2)} minutes')
        sns.kdeplot(a,color = color[i], ax = ax[-1], label = f'average {round(filt_min.iloc[0].total_seconds()/60,2)} minutes')
        ax[i].legend()
        ax[i].set_xlim(0, 45)
        ax[-1].set_xlim(0, 45)
        ax[i].set_xticklabels([])
        ax[i].set_xticks([])
    fig.supxlabel('Time in Minutes')
    
    fig.tight_layout()
    fig.suptitle("Interevent Spacing", ha='center', va='top')
    fig.subplots_adjust(top=0.88)
    fig.supylabel('Occurances')
    #fig.suplegend()
    plt.show()
    return fig,ax
    
    
def hist_outline(dfs):
    fig, ax = plt.subplots(figsize=(10, 8))
    for d,df in enumerate(dfs):
        name = ['correlation', 'triggers']
        month_dict = {i: calendar.month_name[i] for i in range(1, 13)}
        num_months = int(df['month'].nunique())
        color = sns.color_palette()
        #filt_min = filtered_df['interevent_time'].dt.total_seconds()/60
        print(f'there are {num_months} months')
        
        #bins = 80
        for i , month in enumerate(df['month'].unique(), start = 0):
                #month = trigger_df[trigger_df.index.month == month]
                #interevent_spacing = trigger_df['interevent_time'].dt.total_seconds()/60
                #print(month)
            data = df[df['onset'].dt.month == month][['interevent_time']]
            data.dropna()
                
            a = data['interevent_time'].dt.total_seconds()/60
            clean_a = a[np.isfinite(a)]
            filt_min = round(data.mean(),2)
            #color = sns.color_palette()
            
            #print(data), print(type(data))
            #monthly_triggers = trigger_df.groupby(trigger_df['onset'].dt.to_period('M'))['interevent_time']
            bins = np.histogram_bin_edges(a=clean_a, bins='auto')
            #print(bins)
            #ax.scatter(pd.to_datetime(df['onset']).dt.date.unique(), daily_utc)
            #ax[i].hist(a, bins = bins, edgecolor = 'black', label = f'trigger counts for month {month}', color = color[i])
            #ax.axvline(x = filt_min.iloc[0].total_seconds()/60, color = 'black', linestyle = '--', linewidth = 2, label = f'{round(filt_min.iloc[0].total_seconds()/60,2)} minutes')
            sns.kdeplot(a,color = color[d], fill = True, label = f'{name[d]} {month_dict[month]} average {round(filt_min.iloc[0].total_seconds()/60,2)} minutes')
    ax.legend()

    #ax.set_xlim(0, 45)
    #ax.set_xticklabels([])
    #ax.set_xticks([])
    ax.set_xlabel("Time (min)")

    #fig.supxlabel('Time in Minutes')

    fig.tight_layout()
    fig.suptitle(" Histogram for Intervent Trigger Spacing", ha='center', va='top')
    fig.subplots_adjust(top=0.88)
    #fig.supylabel('Occurances')
    #fig.suplegend()
    plt.show()
    return fig, ax

def stat_plotter(correlation, trigger, template_number):
    
    #Definitions
    df = correlation
    correlation_label = 'Correlation'
    COLOR_df = 'blue'
    df1 = trigger
    COLOR_df1 = 'red'
    trigger_label = 'STA/LTA Triggers'
    template_id = template_number
    
    #Calculate hourly/daily metrics
    hourly_counts = df.groupby(df['local'].dt.hour).size() #in local time
    hour_utc = df.groupby(df['onset'].dt.hour).size() #UTC
    daily_counts = df.groupby(df['local'].dt.date).size() #in local time
    daily_utc = df.groupby(df['onset'].dt.date).size()

    #Calculate rolling averages
    df_rolling = df[['onset', 'interevent_time']].set_index('onset')
    df_rolling['interevent_time'] = df_rolling['interevent_time'].dt.total_seconds()/60
    
    df1_rolling = df1[['onset', 'interevent_time']].set_index('onset')
    df1_rolling['interevent_time'] = df1_rolling['interevent_time'].dt.total_seconds()/60
    
    rolling_avg_df = df_rolling.rolling('600s').mean()
    rolling_avg_df1 = df1_rolling.rolling('600s').mean()
    
    #making 2x2 subplots
    fig, axs = plt.subplots(2,2, figsize = (10,8))
    
    fig.suptitle(f'Stats Plot Comparing STA/LTA Picker and Correlation with Template # {template_number+1}', fontsize=16, fontweight='bold')
    
    #Plot hourly variation of signal detection
    axs[0,0].scatter(df['hour_local'].unique(), hourly_counts, label = f'{correlation_label}', color = COLOR_df) #local time
    axs[0,0].set_xlabel('Hours in Local Time (UTC+13)')
    axs[0,0].set_ylabel('Number of Triggers')

    axs[0,0].scatter(df1['hour_local'].unique(), df1.groupby(df1['local'].dt.hour).size(), color = COLOR_df1, label = f'{trigger_label}') #local time
    axs[0,0].set_title('Triggers Grouped by Time of Day correlation vs sta/lta Picker')

    #ax.scatter(pd.to_datetime(df['onset']).dt.date.unique(), daily_utc)
    axs[0,1].scatter(pd.to_datetime(df['onset']).dt.date.unique(), daily_utc/(24), color = COLOR_df) #pick per hour
    axs[0,1].scatter(pd.to_datetime(df1['onset']).dt.date.unique(), df1.groupby(df1['onset'].dt.date).size()/24, color = COLOR_df1)
    axs[0,1].xaxis.set_major_formatter(mdates.DateFormatter('%m-%d'))
    axs[0,1].set_xlabel('Days in UTC Time')
    #ax.set_ylim(5,15)
    axs[0,1].set_title("Average Number of Events per Hour")
    axs[0,1].set_ylabel('Number of Triggers per Hour')

    #HISTOGRAM STUFF
    data1 = df['interevent_time'].dt.total_seconds() / 60
    data2 = df1['interevent_time'].dt.total_seconds() / 60
    
    min_val = min(data1.min(), data2.min())
    max_val = max(data1.max(), data2.max())

    avg_val1 = np.mean(data1)
    avg_val2 = np.mean(data2)
    # 2. Generate 30 equally spaced bins spanning the total range
    shared_bins = np.linspace(min_val, max_val, 31)  # 31 edges create 30 bins
    
    # 3. Plot both using the exact same bins
    axs[1,0].hist([data1, data2], bins=shared_bins, edgecolor='black', 
              color=['blue', 'red'], alpha=0.7)
    
    axs[1, 0].axvline(avg_val1, color = COLOR_df, linestyle='dashed', linewidth=2, label=f'Correlation: {avg_val1:.2f} min')
    axs[1, 0].axvline(avg_val2, color = COLOR_df1, linestyle='dashed', linewidth=2, label=f'STA/LTA Picker: {avg_val2:.2f} min')

    axs[1,0].set_xlabel('Time in Minutes')
    axs[1,0].set_title("Interevent Spacing")
    axs[1,0].set_ylabel('Occurances')
    axs[1,0].legend()
    
    rolling_avg_df.plot(ax=axs[1,1], color = 'blue', legend=False)
    rolling_avg_df1.plot(ax=axs[1,1], color = 'red', legend=False)
    

    axs[1,1].set_ylabel('Rolling average of interevent time (min)')
    axs[1,1].set_title('10 min rolling Average Comparing STA/LTA Picker and Correlator')
    
    fig.legend(['Correlation', 'STA/LTA Trigger'], loc = 'center right')
    fig.tight_layout()

    plt.subplots_adjust(wspace=0.5, hspace=0.5)
    plt.show()
    
    
    return fig, axs

def just_the_times(correlation, trigger):
    from matplotlib.collections import LineCollection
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

    fig, ax = plt.subplots(3, 1, figsize=(10, 8), sharex=True)

    # Only set limits to [0, 1] for ax[0] and ax[1] (event plots)
    #ax[0].set_ylim(0, 1)
    #ax[1].set_ylim(0, 1)

    if not agreements.empty:
        # Convert onsets to matplotlib date numbers
        x_coords_a =  mdates.date2num(agreements['onset'])
        y_coords_a = np.abs(agreements['onset_difference'])

        # Plot individual points along the line
        sc = ax[0].scatter(agreements['onset'], y_coords_a, c=agreements['similarity'].values, cmap='viridis', s=60, zorder=4)
        
        # Add colorbar linked to the Agreements scatter
        cbar = fig.colorbar(sc, ax=ax[0], orientation='vertical', shrink=0.8)
        sc.set_clim(vmin=0, vmax=1)
        cbar.set_label('Similarity')

    # Disagreements plotted on ax[1]
    if not disagreements.empty:
        # Since disagreements have NaN similarity, we plot them at a constant y-level (e.g., 0.5) so they are visible
        y_coords_d = np.full(len(disagreements), 0.5)

        # We color them by their actual onset_difference
        #sc1 = ax[1].scatter(disagreements['onset'], y_coords_d, c=disagreements['onset_difference'], cmap='Reds', s=60, zorder=4)
        #cbar1 = fig.colorbar(sc1, ax=ax[1], orientation='vertical', shrink=0.8)
        #cbar1.set_label('Onset Difference (seconds)')

    # ax[2]
    if not agreements.empty:
        labela = "Agreement"
        ax[2].scatter(agreements['onset'], agreements['onset_difference'], color='blue', marker='o', label=labela, zorder=3)
    #if not disagreements.empty:
        #labeld = "Disagreement"
        #ax[2].scatter(disagreements['onset'], disagreements['onset_difference'], color='red', marker='x', s=60, label=labeld, zorder=3)

    ax[2].xaxis.set_major_formatter(mdates.DateFormatter('%m-%DT%H:%M:%S'))
    ax[2].tick_params(axis='x', rotation=45)

    ax[0].set_title('Agreements')
    ax[1].set_title('Disagreements')
    ax[2].set_title('Differences (Seconds)')

    ax[0].set_ylabel('Agreement Time Difference (s)')
    ax[1].set_yticks([])
    ax[2].set_ylabel('Time Difference (seconds)')

    ax[2].legend(loc='upper right')
    plt.tight_layout()
    plt.show()
    return fig, ax
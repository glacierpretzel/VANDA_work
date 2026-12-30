import sys
from obspy import *
from obspy.signal.trigger import classic_sta_lta, trigger_onset
import matplotlib.pyplot as plt
from obspy.clients.fdsn import Client
import matplotlib.dates as mdates
import argparse
#from obspy.taup import TauPyModel
from obspy.geodetics.base import gps2dist_azimuth
from obspy.geodetics.base import kilometer2degrees
from scipy.signal.windows import hann
import pandas as pd
import numpy as np

def create_parser():
    parser = argparse.ArgumentParser(description="Use Obspy to plot waveforms.")
    parser.add_argument(
        "date1",
        action="store",
        type=str,
        help="Generate plot starting at this time [YYYY-MM-DDTHH:MM:SS]",
    )
    parser.add_argument(
        "date2",
        action="store",
        type=str,
        help="Generate plot starting at this time [YYYY-MM-DDTHH:MM:SS]",
    )
    parser.add_argument(
        "--plot",
        action="store_true",
        help="Generate plot ",
    )

    return parser
    
def picker(date1,date2, plot):
    #----------------------------------------------------
    # Picker thresholds - these will need to be tweaked:
    trigger_on = 3
    trigger_off = 0.5
    #----------------------------------------------------
    # Attach to client
    #client = Client(base_url='http://10.30.5.28:8080', debug=True, user='ken', password='grayling')
    
    client2 = Client("IRIS")
    
    # Get data
    try:
        st = client2.get_waveforms(
            station='VNDA',
            network='*',
            location='*',
            channel='BHN',
            starttime=date1,
            endtime=date2,
            attach_response=True
        )
    except:
        print("Unable to get data!")
        sys.exit()
    
    # Preprocessing
    sr = st[0].stats.sampling_rate
    
    pre_filt = [0.001, 0.005, sr / 2 - 2, sr / 2]
    
    st.remove_response(output = 'DISP', pre_filt = pre_filt, taper=False)
    st.merge(fill_value = 'interpolate')
    
    st.detrend(type="linear")
    st.detrend(type="demean")
    a = st.copy()
    #st.normalize()
    st[0].taper(0.01)
    
    st.filter("bandpass", freqmin=2, freqmax=8)
    
    # Set-up triggers
    sr = st[0].stats.sampling_rate
    
    # Define STA and LTA window lengths (in samples)
    nsta = int(0.5 * sr)  # Short-term window: 0.5 seconds
    nlta = int(3 * sr)    # Long-term window: 3 seconds
    
    # Calculate the STA/LTA characteristic function
    cft = classic_sta_lta(st[0].data, nsta, nlta)
    
    # Identify trigger onsets and offsets as sample indices
    
    triggers = trigger_onset(cft, trigger_on, trigger_off)
    
    #try:
        # Find events
        #cat = client2.get_events(starttime = date1, endtime = date2,  minmagnitude = 5, maxmagnitude = 9)
        #if len(cat) == 0:
            #print('No earthquakes for this time period.')
        #else:
            #print(f"Found {len(cat)} earthquakes.")
    #except Exception as e:
    # Handles API timeouts, connection errors, or bad parameters
        #print(f"An error occurred while fetching data: {e}")

            
 
    #earthquake_set = set(earthquake_times) 
    #triggers = [t for t in initial_triggers if t not in earthquake_set]

    trig_times = []
    peak_amps = []
    sliced_wvf = []

    
    for trigger in triggers:
        onset = st[0].stats.starttime + trigger[0] / sr
        offset = st[0].stats.starttime + trigger[1] / sr
        #slicing the waveform on the onset and offset trigger times. This will be useful for template matching. 
        sliced = st[0].slice(onset,offset)
        
        if len(sliced)>0:
            #Filtering by max amplitude. 
            max_amp = max(abs(sliced.data))
            #print(max_amp)
            if max_amp>0.5E-9: # nm
                trig_times.append([onset, offset]) 
                peak_amps.append(max_amp)
                
                #Making first waveform slightly shorter than the rest of them so I can manually make families for template matching
                slc = st[0].slice(onset-5, offset+5)
                #slc = slc.normalize()
                sliced_wvf.append(slc)
                
                #if max_amp > 1.4E-8:
                    #print(f'Thats a big one!')
    
    #trig_times.write(f'trig_times_{st[0].stats.starttime}.csv', )
    # Plot the results ------------------------------

    if plot==True:
        fig, ax = plt.subplots(1)
        
        # Plot the waveform
        st[0].taper(0.01)
        start = st[0].stats.starttime
        #time = np.range(start, start+60*60, len(st[0].data))
        ax.plot(st[0].times("matplotlib"), st[0].data, "k-", label = st[0].stats.channel)
        
        # Plot the triggers
        k = 0
        for t in trig_times:
            t1 = mdates.date2num(t[0].datetime)
            t2 = mdates.date2num(t[1].datetime)
            if k == 0:
                ax.axvspan(t1, t2, color="red", alpha=0.3, label="Trigger")
            else:
                ax.axvspan(t1, t2, color="red", alpha=0.3)
            k = k + 1
        
        # Labels and such
        ax.set_ylabel('Normalized Displacement m')
        ax.set_xlabel('%s [UTC]' % st[0].stats.starttime.strftime('%Y-%m-%d'))
        ax.legend()
        tfmt = mdates.DateFormatter('%H:%M:%S')
        fig.autofmt_xdate(rotation=45)
        ax.xaxis.set_major_formatter(tfmt)
        ax.xaxis_date()
        # Turn on a grids
        ax.grid(True, 'both')     
        # Title
        ax.title.set_text('VNDA Signals')
        plt.show()
        
    return st, trig_times, peak_amps, sliced_wvf, a
    
#args = create_parser().parse_args()

#date1 = UTCDateTime(args.date1)
#date2 = UTCDateTime(args.date2)
#plot = args.plot

#st, trig_times, peak_amps, sliced_wvf, a = picker(date1, date2, plot)
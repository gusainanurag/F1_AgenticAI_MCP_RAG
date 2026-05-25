import fastf1
import pandas as pd
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CACHE_DIR = os.path.join(BASE_DIR, "cache")

os.makedirs(CACHE_DIR, exist_ok=True)
fastf1.Cache.enable_cache(CACHE_DIR)
fastf1.set_log_level('WARNING')


class F1Session:
  def __init__(self, year, venue):
    self.year = year
    self.venue = venue
    self.session = fastf1.get_session(year, venue, "R")
    self.session.load(laps=True, telemetry=False, weather=False, messages=False)
    
  def get_lap_times(self, driver):
    
    df = self.session.laps.pick_drivers(driver)
    df = df[(df['IsAccurate'] == True) & (df['Deleted'] != True)]
    df["LapTime(s)"] = df["LapTime"].dt.total_seconds()
    df["Sector1Time(s)"] = df["Sector1Time"].dt.total_seconds()
    df["Sector2Time(s)"] = df["Sector2Time"].dt.total_seconds()
    df["Sector3Time(s)"] = df["Sector3Time"].dt.total_seconds()
    df = df[['Driver', 'LapNumber', 'LapTime(s)', 'Stint', 'Compound', 'TyreLife', 
            'Sector1Time(s)', 'Sector2Time(s)', 'Sector3Time(s)', 'SpeedI1', 
            'SpeedI2', 'SpeedFL', 'SpeedST']]
    return df

  def get_tire_strategy(self):

    df = self.session.laps
    df = df[(df['IsAccurate'] == True) & (df['Deleted'] != True)]
    df = df.groupby(['Driver', 'Stint', 'Compound']).agg(
        LapStart = ('LapNumber', 'min'), 
        LapEnd = ('LapNumber', 'max')
        )
    df['TotalLaps'] = df['LapEnd']-df['LapStart']+1
    return df.reset_index()


  def get_pit_stops(self):

    df = self.session.laps
    df_copy = df.copy()
    df = df[['Driver', 'LapNumber', 'PitInTime']]
    df_copy = df_copy[['Driver', 'LapNumber', 'PitOutTime']]
    df_copy['LapNumber'] = df['LapNumber']-1
    merged_df = df.merge(df_copy, on=['LapNumber', 'Driver'], how = 'inner')
    df = merged_df[(merged_df['PitInTime'].notna())&(merged_df['PitOutTime'].notna())]
    df['PitDuration(s)'] = (df['PitOutTime']-df['PitInTime']).dt.total_seconds()
    return df[['Driver', 'PitInTime', 'PitOutTime', 'LapNumber', 'PitDuration(s)']]

  def get_sector_times(self):

    df = self.session.laps
    df = df[(df['IsAccurate'] == True) & (df['Deleted'] != True)]
    df["Sector1Time(s)"] = df["Sector1Time"].dt.total_seconds()
    df["Sector2Time(s)"] = df["Sector2Time"].dt.total_seconds()
    df["Sector3Time(s)"] = df["Sector3Time"].dt.total_seconds()
    df = df[['Driver', 'LapNumber', 'Sector1Time(s)', 'Sector2Time(s)', 'Sector3Time(s)']]
    return df
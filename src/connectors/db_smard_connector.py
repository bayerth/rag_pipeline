import logging

# Configure logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger("db_access")

import numpy as np
import pandas as pd
import mysql.connector
from sqlalchemy import create_engine, text

SAMPLING_RATE_HOURLY = '60T'

""" -------------------------------------------------------------------
    DB Connection 
    -------------------------------------------------------------------
"""

DATABASE = 'smard'
CONFIG_LOCALHOST = {
        'user': 'smard',
        'password': 'smard!user',
        'host': '127.0.0.1',
        'database': DATABASE,
        'raise_on_warnings': True
        }

""" -------------------------------------------------------------------
    Constants  
    -------------------------------------------------------------------
"""

DB_TABLE_PRODUCTION = 'production_test'
DB_TABLE_PRICE = 'price'
DB_TABLE_CURRENT_FLOW = 'current_flow'
DB_TABLE_CONSUMPTION = 'consumption'

VIEW_CONSUMPTION = "v_rcr_ger"
VIEW_CURRENT_FLOW = "v_current_flow"
VIEW_PRODUCTION = "v_rp"
# VIEW_CONSUMPTION_HOURLY = 'v_rcr_ger_h'
VIEW_PRODUCTION_HOURLY = "v_rp_h"
VIEW_CONSUMPTION_DAILY = "v_rc_ger_daily"
VIEW_PRODUCTION_DAILY = "v_rp_ger_daily"
VIEW_INSTALLED_POWER = "v_power_ger"
VIEW_IMP_EXP = "v_imp_exp"

VIEW_PRICE = 'v_price'
VIEW_PRICE_HOURLY = 'v_price_h'

VIEW_POWER = "v_power_ger"

SELECT_STRING = "SELECT * FROM {}.{}"
SELECT_STRING_WHERE = "SELECT * FROM {}.{} WHERE {}"
WHERE_DATE_RANGE_STRING = "DATE(timestamp) BETWEEN \'{}\' AND  \'{}\'"
COPYRIGHT_DATA = 'Bundesnetzagentur | SMARD.de'
MYSQL_CONNECTION_STRING = 'mysql+pymysql://{}:{}@127.0.0.1/{}'

# AGGREGATE_SELECT = "select timestamp , sum(consumption)  from smard.v_rc_ger  group by round(unix_timestamp(timestamp)/(2*60 * 60))"
AGGREGATE_GROUP_BY_HOUR = "group by round(unix_timestamp(timestamp)/({}*60 * 60))"

# MYSQL_CONNECTION_STRING = 'mysql+pymysql://smard:2020_smard@127.0.0.1/smard'

COLUMN_NAMES_PRODUCTION_DB = (
        'timestamp', 'biomass', 'hydropower', 'wind_offshore', 'wind_onshore', 'photovoltaics', 'other_renewable',
        'nuclear',
        'brown_coal', 'hard_coal', 'natural_gas', 'pump_storage', 'other_conventional')

COLUMN_NAMES_PRICE_DB = (
        "timestamp",
        "ger_lux",
        "neighbours",
        "belgium",
        "den_1",
        "den_2",
        "france",
        "netherlands",
        "norway_2",
        "austria",
        "poland",
        "sweden_4",
        "switzerland",
        "czech",
        "italy_n",
        "slovenia",
        "hungary"
        )

COLUMN_NAMES_CURRENT_FLOW_DB = ['timestamp',  # 'net_export', better calculated
                                'exp_netherlands', 'imp_netherlands',
                                'exp_switzerland', 'imp_switzerland',
                                'exp_denmark', 'imp_denmark',
                                'exp_czech', 'imp_czech',
                                'exp_lux', 'imp_lux',
                                'exp_sweden', 'imp_sweden',
                                'exp_aut', 'imp_aut',
                                'exp_france', 'imp_france',
                                'exp_poland', 'imp_poland',
                                'exp_nor', 'imp_nor',
                                'exp_belgium', 'imp_belgium']

COLUMN_NAMES_CONSUMPTION_DB = ['timestamp', 'consumption']

DB_CONFIGURATIONS = {
        'production': {'table': DB_TABLE_PRODUCTION, 'columns': COLUMN_NAMES_PRODUCTION_DB, 'augment_data': True},
        'price': {'table': DB_TABLE_PRICE, 'columns': COLUMN_NAMES_PRICE_DB, 'augment_data': True},
        'current_flow': {'table': DB_TABLE_CURRENT_FLOW, 'columns': COLUMN_NAMES_CURRENT_FLOW_DB,
                         'augment_data': False},
        'consumption': {'table': DB_TABLE_CONSUMPTION, 'columns': COLUMN_NAMES_CONSUMPTION_DB, 'augment_data': False}}

DATE_FORMAT_STRING = "%Y-%m-%d %H:%M:00"

DATA_TYPES_DATE_2 = [np.dtype('U10'), np.dtype('U5')]
DATA_TYPES_DATE_3 = [np.dtype('U10'), np.dtype('U5'), np.dtype('U5')]

REALIZED = 'R'
REGION_GERMANY = 3

VIEW_NAMES = {'production': VIEW_PRODUCTION, 'consumption': VIEW_CONSUMPTION, 'price': VIEW_PRICE,
              'current_flow': VIEW_CURRENT_FLOW, 'installed_power': VIEW_INSTALLED_POWER,
              'imp_exp': VIEW_IMP_EXP}

""" 
----------------------------------------------------------------
    load from db
------------------------------------------------------------------- 
"""


def load_db_query(query_string,
                  resampling_rate=None,
                  config=CONFIG_LOCALHOST,
                  interpolate_zeros=1,
                  index_col='timestamp'
                  ):
    """

    :param query_string
    :param resampling_rate:
    :param config:
    :param interpolate_zeros:
    :return:
    """
    db_connection = get_connection(config=config)
    print("Data provided by " + COPYRIGHT_DATA)
    print(query_string)
    try:
        frame = pd.read_sql(query_string, db_connection, index_col=index_col)
        db_connection.close()
    except Exception as e:
        print(f"Error {str(e)} for query: {query_string}")
        db_connection.close()
        raise e
    if frame.empty:
        raise Exception(f"no data found for query {query_string}")
    # frame.rename(columns={'timestamp': 'date_time'})
    # frame.index = pd.DatetimeIndex(frame.timestamp)
    # frame.index = pd.DatetimeIndex(frame.date_time)
    pd.set_option('display.expand_frame_repr', False)
    if resampling_rate is not None:
        frame = frame.resample(resampling_rate).sum()
    augment_missing_single_entries(frame, max_nr_of_values=interpolate_zeros)
    return frame


def load_db_g(
        start_date='1970-01-01', end_date='2099-12-31', table_name=None, predicted=False, resampling_rate=None,
        config=CONFIG_LOCALHOST, interpolate_zeros=1
        ):
    """

    :param start_date:
    :param end_date:
    :param table_name:
    :param predicted:
    :param resampling_rate:
    :param config:
    :param interpolate_zeros:
    :return:
    """
    db_connection = get_connection(config=config)
    query_string = SELECT_STRING_WHERE.format(
            config['database'], table_name,
            WHERE_DATE_RANGE_STRING.format(start_date, end_date)
            )
    return load_db_query(query_string=query_string, resampling_rate=resampling_rate, config=config)


def load_db(
        start_date='1970-01-01',
        end_date='2099-12-31',
        data='production',
        daily=False,
        resampling_rate=SAMPLING_RATE_HOURLY,
        drop_columns=None,
        **kwargs
        ):
    """

    :param start_date:
    :param end_date:
    :param data:
    :param daily:
    :param resampling_rate:
    :param kwargs:
    :return:
    """
    suffix_for_aggregation = ""
    try:
        view_name = VIEW_NAMES[data]
    except KeyError:
        raise Exception(f"no view for data={data} found")

    if daily is False:
        if resampling_rate == SAMPLING_RATE_HOURLY:
            suffix_for_aggregation = '_h'
        elif resampling_rate is not None:
            if 'Q' in resampling_rate or 'D' in resampling_rate or 'W' in resampling_rate or 'M' in resampling_rate:
                suffix_for_aggregation = '_d'
        else:  # unkown argument, set to hour
            suffix_for_aggregation = '_h'
    else:
        suffix_for_aggregation = '_d'

    view_name = view_name + suffix_for_aggregation
    dataframe = load_db_g(start_date, end_date, view_name, **kwargs)
    if drop_columns is not None:
        dataframe = dataframe.drop(columns=drop_columns, errors='ignore')
    if resampling_rate is None:
        resampling_rate = SAMPLING_RATE_HOURLY
    return dataframe.resample(resampling_rate).sum()


def load_db_power(start_date='1970-01-01', end_date='2099-12-31'):
    view_name = VIEW_POWER
    return load_db_g(start_date, end_date, view_name)


def get_connection(config=CONFIG_LOCALHOST):
    connection_string = MYSQL_CONNECTION_STRING.format(config['user'], config['password'], config['database'])
    sqlEngine = create_engine(connection_string, pool_recycle=3600)
    dbConnection = sqlEngine.connect()
    return dbConnection


def execute_sql(connection, sql_statement):
    return connection.execute(text(sql_statement))


def load_cons_db(start_date='1970-01-01', end_date='2099-12-31', predicted=False, config=CONFIG_LOCALHOST):
    cnx = mysql.connector.connect(**config)
    cursor = cnx.cursor()

    query_string = SELECT_STRING_WHERE.format(
            config['database'], VIEW_CONSUMPTION, WHERE_DATE_RANGE_STRING.format(
                    start_date, end_date
                    )
            )
    print("Data provided by " + COPYRIGHT_DATA)
    print(query_string)
    query = (query_string)
    cursor.execute(query)

    timestamps = []
    values = []
    for (timestamp, consumption) in cursor:
        # print(timestamp, consumption)
        timestamps.append(timestamp)
        values.append(consumption)
    cnx.close()

    index = pd.DatetimeIndex(timestamps, freq='infer')
    s_consumption = pd.Series(values, index)
    return s_consumption


# sc = load_cons_db()
# print(sc.index.month)


# def load_prod_db(start_date='1970-01-01', end_date='2099-12-31', predicted=False):
#     sqlEngine = create_engine('mysql+pymysql://smard:2020_smard@127.0.0.1/smard', pool_recycle=3600)
#     dbConnection = sqlEngine.connect()
#     query_string = SELECT_STRING_WHERE.format(config['database'], "v_rp_ger", WHERE_DATE_RANGE_STRING.format(
#             start_date, end_date
#             )
#                                               )
#     print("Data provided by " + COPYRIGHT_DATA)
#     print(query_string)
#     frame = pd.read_sql(query_string, dbConnection);
#     pd.set_option('display.expand_frame_repr', False)
#     return frame


# todo: Move to smard_basic?

def augment_missing_single_entries(dataframe, max_nr_of_values=1):
    if max_nr_of_values < 1:
        return 0
    series = dataframe.sum(axis=1)
    zero_series = series[series == 0]
    nr_of_zeros = len(zero_series)
    if nr_of_zeros <= max_nr_of_values:
        if len(zero_series) > 0:
            for tmstp in zero_series.index:
                index = dataframe.index.get_loc(tmstp)
                for column in dataframe.columns:
                    value = dataframe[column][index - 1:index + 2].sum() / 2
                    dataframe[column].iloc[index] = value
    else:
        print("too many zeros: {:,.0f} instead of {}".format(nr_of_zeros, max_nr_of_values))
        nr_of_zeros *= -1
    return nr_of_zeros

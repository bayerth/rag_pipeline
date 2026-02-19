import logging
from sqlalchemy import create_engine, text

SMARD_LOCAL = {
        'user': 'smard',
        'password': 'smard!user',
        'host': '127.0.0.1',
        'database': 'smard'
        }

DB_TABLE_PRODUCTION = 'production_test'
DB_TABLE_PRICE = 'price'
DB_TABLE_CURRENT_FLOW = 'current_flow'
DB_TABLE_CONSUMPTION = 'consumption'
DB_TABLE_POWER = 'power'

VIEW_CONSUMPTION = "v_rcr_ger"
VIEW_CURRENT_FLOW = "v_current_flow"
VIEW_PRODUCTION = "v_rp"
VIEW_CONSUMPTION_HOURLY = 'v_rcr_ger_h'
VIEW_PRODUCTION_HOURLY = "v_rp_h"
VIEW_CONSUMPTION_DAILY = "v_rc_ger_daily"
VIEW_PRODUCTION_DAILY = "v_rp_ger_daily"
VIEW_INSTALLED_POWER = "v_power_ger"
VIEW_IMP_EXP = "v_imp_exp"

# Dictionary mapping tables to their corresponding views
TABLE_VIEW_MAP = {
        DB_TABLE_PRODUCTION: VIEW_PRODUCTION_HOURLY,
        DB_TABLE_CURRENT_FLOW: VIEW_CURRENT_FLOW,
        DB_TABLE_CONSUMPTION: VIEW_CONSUMPTION_HOURLY,
        DB_TABLE_PRICE: 'v_price',
        DB_TABLE_POWER: VIEW_INSTALLED_POWER
        }

SMARD_DB_INFO = """
information about the electricity-market: Production, consumption, import export, and prices (in euro per mwh). Unit mwh. 
Views are based on hourly data. Do not use tables.
"""


def get_table_view(table_name):
    return TABLE_VIEW_MAP.get(table_name)


def get_database_info() -> str:
    return SMARD_DB_INFO


class DBAccess:
    def __init__(self, config, schema=None, description="", logger=None):
        """
        Initializes the DBAccess with configuration data and schema.
        
        Args:
            config: A dictionary containing connection parameters:
                    'user', 'password', 'host', 'database'.
            schema: The database schema to use.
            logger: An optional logger instance.
        """
        self.config = config
        self.schema = schema or config.get('database')
        self.description = description
        self.logger = logger or logging.getLogger(__name__)

        # MySQL connection string format (matching db_smard_connector.py)
        # Using 127.0.0.1 as default host if not provided in config
        host = config.get('host', '127.0.0.1')
        self.connection_string = f"mysql+pymysql://{config['user']}:{config['password']}@{host}/{self.schema}"
        self.logger.debug(f"connected to database: {self.schema}")

        try:
            self.engine = create_engine(self.connection_string, pool_recycle=3600)
            self.connection = self.engine.connect()
            self.logger.info(f"Successfully connected to database: {config['database']} at {host}")
        except Exception as e:
            self.logger.error(f"Failed to connect to database: {e}")
            raise e

    def augment_query_with_schema(self, sql_statement):
        sql_with_use = f"USE {self.schema}; {sql_statement}" if self.schema else sql_statement
        return text(sql_with_use)

    def execute_sql_raw(self, sql_statement):
        """Executes a SQL statement using the stored connection without any processing."""
        # sql_statement = self.augment_query_with_schema(sql_statement)
        self.logger.debug(f"Executing raw SQL: {sql_statement}")
        return self.connection.execute(text(sql_statement))

    def execute_sql(self, sql_statement):
        """
        Executes a SQL statement using the stored connection.
        
        Args:
            sql_statement: The SQL string to execute.
        Returns:
            The result of the execution.
        """
        self.logger.debug(f"Executing SQL: {sql_statement}")
        try:
            return self.connection.execute(text(sql_statement)).mappings().all()
        except Exception as e:
            self.logger.error(f"Error executing SQL: {e}")
            raise e

    def close(self):
        """Closes the connection."""
        if self.connection:
            self.connection.close()
            self.logger.info("Database connection closed.")

    def get_tables(self):
        tables = self.execute_sql(
                f"select  TABLE_NAME from information_schema.TABLES where table_schema='{self.schema}' and TABLE_TYPE='BASE TABLE'"
                )
        return [x['TABLE_NAME'] for x in tables]

    def get_table_description(self, table_name):
        desc = self.execute_sql(f"describe {self.schema}.{table_name}")
        description = [dict(row) for row in desc]
        return description


if __name__ == "__main__":
    # Example usage (would fail without a real DB, but shows structure)
    logging.basicConfig(level=logging.DEBUG)
    test_config = {
            'user': 'smard',
            'password': 'smard!user',
            'host': '127.0.0.1',
            'database': 'smard'
            }
    try:
        db = DBAccess(test_config, schema='smard')
        # result = db.execute_sql("SELECT 1")
        # print(result.fetchone())
        # tables = db.get_tables()
        # for t in tables:
        #     print(t)
        db.close()
    except Exception as e:
        print(f"Could not complete test: {e}")

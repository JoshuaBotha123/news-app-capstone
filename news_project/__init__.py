"""Project package.

PyMySQL is a pure-Python MariaDB/MySQL driver that installs on any
operating system without a compiler. These lines let Django use it in
place of the mysqlclient package.
"""
try:
    import pymysql

    pymysql.version_info = (2, 2, 7, "final", 0)
    pymysql.install_as_MySQLdb()
except ImportError:  # mysqlclient is installed instead, which is fine.
    pass

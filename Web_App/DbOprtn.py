import sqlite3
import os
import sys
from pathlib import Path
from datetime import datetime


class DbOprtn:
    def __init__(self, db_name=""):
        relative_path = Path(f"../Db/{db_name}")
        db_location = relative_path.resolve()
        self.conn = sqlite3.connect(db_location)
        self.conn.row_factory = sqlite3.Row  # Return rows as dict-like objects

    def get_query_executor(self):
        return self.conn.cursor()

    def commit_n_close(self):
        self.conn.commit()
        self.conn.close()

    def create_table(self):
        query_executor = self.get_query_executor()
        query_executor.execute('''CREATE TABLE IF NOT EXISTS ciphers (id INTEGER PRIMARY KEY, cipher TEXT)''')
        query_executor.execute('''CREATE TABLE IF NOT EXISTS cipher_generated (is_generated TEXT)''')
        query_executor.execute('''CREATE TABLE IF NOT EXISTS secrets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            app_name TEXT NOT NULL,
            username TEXT,
            secret BLOB NOT NULL,
            website TEXT,
            category TEXT,
            notes TEXT,
            created_at TEXT,
            updated_at TEXT
        )''')
        query_executor.close()

    def insert_into_table(self, table_name, column_name, data):
        query_executor = self.get_query_executor()
        query_executor.execute("INSERT INTO " + table_name + " (" + column_name + ") VALUES (?)", (str(data),))
        query_executor.close()

    def get_data_frm_table(self, table_name, column_name):
        query_executer = self.get_query_executor()
        query_executer.execute("SELECT " + column_name + " FROM " + table_name)
        data = query_executer.fetchall()
        query_executer.close()
        return data

    # NEW METHODS FOR COMPREHENSIVE DATABASE OPERATIONS
    def execute_query(self, query, params=()):
        """Execute a query and return cursor"""
        cursor = self.get_query_executor()
        cursor.execute(query, params)
        return cursor

    def fetch_one(self, query, params=()):
        """Execute query and fetch one result"""
        cursor = self.execute_query(query, params)
        result = cursor.fetchone()
        cursor.close()
        return result

    def fetch_all(self, query, params=()):
        """Execute query and fetch all results"""
        cursor = self.execute_query(query, params)
        results = cursor.fetchall()
        cursor.close()
        return results

    def get_table_columns(self, table_name="secrets"):
        """Return list of column names in table"""
        cursor = self.execute_query(f"PRAGMA table_info({table_name})")
        cols = [r["name"] for r in cursor.fetchall()]
        cursor.close()
        return cols

    def get_current_timestamp(self):
        """Get current system time in 24-hour format with timezone"""
        # Format: YYYY-MM-DD HH:MM:SS (24-hour format)
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def list_entries(self):
        """Return all rows from secrets table (only non-secret columns included) - PRESERVES ORIGINAL FUNCTIONALITY"""
        cols = self.get_table_columns("secrets")
        # exclude 'secret' column content from listing; include metadata columns if present
        show_cols = [c for c in cols if c != "secret"]
        if not show_cols:
            show_cols = ["id"]  # fallback
        col_sql = ", ".join(show_cols)

        cursor = self.execute_query(f"SELECT {col_sql} FROM secrets ORDER BY app_name COLLATE NOCASE")
        rows = cursor.fetchall()
        results = []
        for r in rows:
            obj = {k: r[k] for k in r.keys()}
            results.append(obj)
        cursor.close()
        return results

    def fetch_secret_blob(self, secret_id):
        """Get secret blob by ID - PRESERVES ORIGINAL FUNCTIONALITY"""
        cursor = self.execute_query("SELECT secret FROM secrets WHERE id = ?", (secret_id,))
        row = cursor.fetchone()
        if row is None:
            cursor.close()
            return None
        val = row["secret"]
        # sqlite returns bytes for BLOB; for TEXT it's str
        if isinstance(val, str):
            result = val.encode()  # return bytes
        else:
            result = val
        cursor.close()
        return result

    def get_secret_metadata(self, entry_id):
        """Get secret metadata by ID (excluding the secret blob)"""
        cols = self.get_table_columns("secrets")
        select_cols = ", ".join([c for c in cols if c != "secret"])

        cursor = self.execute_query(f"SELECT {select_cols} FROM secrets WHERE id = ?", (entry_id,))
        row = cursor.fetchone()
        result = None
        if row:
            result = {k: row[k] for k in row.keys()}
        cursor.close()
        return result

    def insert_secret(self, data_dict):
        """Insert a new secret entry with proper system timestamp handling"""
        current_time = self.get_current_timestamp()

        columns = ["app_name", "secret", "created_at", "updated_at"]
        placeholders = ["?", "?", "?", "?"]
        values = [data_dict["app_name"], data_dict["secret"], current_time, current_time]

        optional_fields = ["username", "website", "category", "notes"]
        for field in optional_fields:
            if data_dict.get(field):
                columns.append(field)
                placeholders.append("?")
                values.append(data_dict[field])

        query = f"INSERT INTO secrets ({', '.join(columns)}) VALUES ({', '.join(placeholders)})"
        cursor = self.execute_query(query, values)
        new_id = cursor.lastrowid
        cursor.close()
        return new_id

    def update_secret(self, entry_id, data_dict):
        """Update an existing secret entry with system timestamp"""
        current_time = self.get_current_timestamp()

        updates = ["app_name = ?", "updated_at = ?"]
        values = [data_dict["app_name"], current_time]

        optional_fields = ["username", "website", "category", "notes"]
        for field in optional_fields:
            if field in data_dict:
                updates.append(f"{field} = ?")
                values.append(data_dict[field])

        # Handle password update if provided
        if data_dict.get("secret"):
            updates.append("secret = ?")
            values.append(data_dict["secret"])

        # Add entry_id for WHERE clause
        values.append(entry_id)

        query = f"UPDATE secrets SET {', '.join(updates)} WHERE id = ?"
        cursor = self.execute_query(query, values)
        rowcount = cursor.rowcount
        cursor.close()
        return rowcount > 0

    def delete_secret(self, entry_id):
        """Delete a secret entry by ID"""
        cursor = self.execute_query("DELETE FROM secrets WHERE id = ?", (entry_id,))
        rowcount = cursor.rowcount
        cursor.close()
        return rowcount > 0

    def get_database_stats(self):
        """Get database statistics for health monitoring - PROPERLY FIXED"""
        stats = {}

        # Get total entries count
        cursor = self.execute_query("SELECT COUNT(*) as count FROM secrets")
        stats['total_entries'] = cursor.fetchone()['count']
        cursor.close()

        # Get database size
        cursor = self.execute_query(
            "SELECT page_count * page_size as size FROM pragma_page_count(), pragma_page_size()")
        stats['database_size_bytes'] = cursor.fetchone()['size']
        cursor.close()

        # Get ID range info
        cursor = self.execute_query("SELECT MIN(id) as min_id, MAX(id) as max_id FROM secrets")
        id_range = cursor.fetchone()
        cursor.close()

        if id_range['min_id'] is not None and id_range['max_id'] is not None:
            stats['min_id'] = id_range['min_id']
            stats['max_id'] = id_range['max_id']
            # Calculate range from 1 to max_id (all IDs that have ever been allocated)
            # This is the TRUE measure of fragmentation
            stats['total_ids_allocated'] = id_range['max_id']
        else:
            # Empty database
            stats['min_id'] = 0
            stats['max_id'] = 0
            stats['total_ids_allocated'] = 0

        return stats

    def vacuum_database(self):
        """Optimize database and reclaim space - CALL THIS OCCASIONALLY"""
        # Commit any pending transaction first
        self.conn.commit()

        cursor = self.get_query_executor()
        cursor.execute("VACUUM")
        cursor.close()

        # Commit after VACUUM
        self.conn.commit()
        print("Database vacuum completed")

    def get_deleted_entries_report(self):
        """Report on deleted entries pattern - for monitoring only"""
        # This is just for information, not for resetting IDs
        cursor = self.execute_query("""
            WITH all_ids AS (
                SELECT id FROM secrets
                UNION ALL
                SELECT seq AS id FROM (
                    WITH RECURSIVE seq(seq) AS (
                        SELECT 1
                        UNION ALL
                        SELECT seq+1 FROM seq
                        WHERE seq < (SELECT MAX(id) FROM secrets)
                    )
                    SELECT seq FROM seq
                )
            )
            SELECT a.id AS missing_id
            FROM all_ids a
            LEFT JOIN secrets s ON a.id = s.id
            WHERE s.id IS NULL
            ORDER BY a.id
        """)
        missing_ids = [row['missing_id'] for row in cursor.fetchall()]
        cursor.close()
        return missing_ids

    def get_advanced_diagnostics(self):
        """Get advanced database diagnostics with empty database handling"""
        diagnostics = {}

        # Basic stats
        stats = self.get_database_stats()
        diagnostics.update(stats)

        # Table info
        cursor = self.execute_query("SELECT name FROM sqlite_master WHERE type='table'")
        tables = [row['name'] for row in cursor.fetchall()]
        diagnostics['tables'] = tables
        cursor.close()

        # Secrets table specific diagnostics - handle empty database case
        total_entries = stats['total_entries']

        if total_entries > 0:
            cursor = self.execute_query("""
                SELECT 
                    COUNT(*) as total_entries,
                    COUNT(DISTINCT app_name) as unique_apps,
                    COUNT(DISTINCT username) as unique_usernames,
                    COUNT(DISTINCT category) as unique_categories,
                    SUM(LENGTH(secret)) as total_secret_size,
                    AVG(LENGTH(secret)) as avg_secret_size
                FROM secrets
            """)
            table_stats = cursor.fetchone()
            diagnostics.update(dict(table_stats))
            cursor.close()

            # ID fragmentation analysis - only if we have entries
            cursor = self.execute_query("""
                WITH id_gaps AS (
                    SELECT 
                        id,
                        LAG(id) OVER (ORDER BY id) as prev_id,
                        id - LAG(id) OVER (ORDER BY id) - 1 as gap_size
                    FROM secrets
                    ORDER BY id
                )
                SELECT 
                    COUNT(*) as total_gaps,
                    COALESCE(SUM(gap_size), 0) as total_gap_size,
                    COALESCE(MAX(gap_size), 0) as max_gap_size,
                    COALESCE(AVG(gap_size), 0) as avg_gap_size
                FROM id_gaps 
                WHERE gap_size > 0
            """)
            gap_stats = cursor.fetchone()
            diagnostics.update(dict(gap_stats))
            cursor.close()

            # Category distribution
            cursor = self.execute_query("""
                SELECT 
                    category,
                    COUNT(*) as count,
                    ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM secrets), 2) as percentage
                FROM secrets 
                GROUP BY category 
                ORDER BY count DESC
            """)
            diagnostics['category_distribution'] = [dict(row) for row in cursor.fetchall()]
            cursor.close()

            # Recent activity
            cursor = self.execute_query("""
                SELECT 
                    COUNT(*) as recent_entries,
                    MAX(created_at) as last_created,
                    MAX(updated_at) as last_updated
                FROM secrets 
                WHERE datetime(created_at) > datetime('now', '-7 days')
                OR datetime(updated_at) > datetime('now', '-7 days')
            """)
            activity_stats = cursor.fetchone()
            diagnostics.update(dict(activity_stats))
            cursor.close()

            # Ensure min_id is properly set even for small datasets
            if diagnostics.get('min_id') is None or diagnostics.get('min_id') == 0:
                cursor = self.execute_query("SELECT MIN(id) as min_id FROM secrets")
                min_id_result = cursor.fetchone()
                diagnostics['min_id'] = min_id_result['min_id'] if min_id_result and min_id_result[
                    'min_id'] is not None else 1
                cursor.close()
        else:
            # Empty database case - set default values
            diagnostics.update({
                'unique_apps': 0,
                'unique_usernames': 0,
                'unique_categories': 0,
                'total_secret_size': 0,
                'avg_secret_size': 0,
                'total_gaps': 0,
                'total_gap_size': 0,
                'max_gap_size': 0,
                'avg_gap_size': 0,
                'category_distribution': [],
                'recent_entries': 0,
                'last_created': None,
                'last_updated': None,
                'min_id': 0,
                'max_id': 0
            })

        return diagnostics

    def reset_sequence_if_needed(self):
        """Reset SQLite sequence if ID efficiency is very low, database is empty, or starting ID is not 1"""
        try:
            # Check if we should reset (more than 50% fragmentation OR empty database OR starting ID not 1)
            diagnostics = self.get_advanced_diagnostics()
            total_entries = diagnostics.get('total_entries', 0)
            min_id = diagnostics.get('min_id', 0)
            max_id = diagnostics.get('max_id', 0)
            total_gap_size = diagnostics.get('total_gap_size', 0)

            # Case 1: Empty database - always reset sequence
            if total_entries == 0:
                # Reset the sqlite_sequence table for secrets table
                cursor = self.execute_query("DELETE FROM sqlite_sequence WHERE name='secrets'")
                cursor.close()
                self.conn.commit()
                print("Sequence reset for empty database")
                return True

            # Case 2: Starting ID is not 1 - reset sequence to improve efficiency
            if min_id > 1:
                print(f"Starting ID is {min_id}, resetting sequence to improve efficiency")
                return self._perform_sequence_reset()

            # Case 3: High fragmentation (> 50%)
            fragmentation_ratio = total_gap_size / (total_entries + total_gap_size) if (
                                                                                                   total_entries + total_gap_size) > 0 else 0

            # Only reset if fragmentation is very high (> 50%)
            if fragmentation_ratio > 0.5:
                print(f"High fragmentation detected ({fragmentation_ratio:.1%}), resetting sequence")
                return self._perform_sequence_reset()

            return False

        except Exception as e:
            print(f"Error resetting sequence: {e}")
            return False

    def _perform_sequence_reset(self):
        """Helper method to perform the actual sequence reset operation"""
        try:
            # Commit any pending transaction before VACUUM
            self.conn.commit()

            # Create temporary table
            self.execute_query("""
                CREATE TEMPORARY TABLE secrets_backup AS 
                SELECT * FROM secrets ORDER BY id
            """)

            # Drop and recreate main table
            self.execute_query("DROP TABLE secrets")
            self.execute_query("""
                CREATE TABLE secrets (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    app_name TEXT NOT NULL,
                    username TEXT,
                    secret BLOB NOT NULL,
                    website TEXT,
                    category TEXT,
                    notes TEXT,
                    created_at TEXT,
                    updated_at TEXT
                )
            """)

            # Copy data back (this will reset IDs)
            self.execute_query("""
                INSERT INTO secrets 
                SELECT NULL, app_name, username, secret, website, category, notes, created_at, updated_at
                FROM secrets_backup
            """)

            # Drop temporary table
            self.execute_query("DROP TABLE secrets_backup")

            # Vacuum to reclaim space (commit first)
            self.conn.commit()
            self.vacuum_database()

            print("Sequence reset completed successfully")
            return True
        except Exception as e:
            print(f"Error performing sequence reset: {e}")
            return False

    def export_database_report(self):
        """Generate comprehensive database report"""
        diagnostics = self.get_advanced_diagnostics()

        # Calculate ID efficiency safely to avoid division by zero
        total_entries = diagnostics.get('total_entries', 0)
        max_id = diagnostics.get('max_id', 0)

        # Handle empty database case
        if total_entries == 0:
            id_efficiency = 0.0
            fragmentation_ratio = 0.0
        else:
            id_efficiency = round((total_entries / max_id) * 100, 1) if max_id > 0 else 0.0
            total_gap_size = diagnostics.get('total_gap_size', 0)
            fragmentation_ratio = round((total_gap_size / (total_entries + total_gap_size)) * 100, 1) if (
                                                                                                                     total_entries + total_gap_size) > 0 else 0.0

        report = {
            'timestamp': self.get_current_timestamp(),
            'basic_stats': {
                'total_entries': total_entries,
                'database_size_mb': round(diagnostics.get('database_size_bytes', 0) / (1024 * 1024), 2),
                'id_range': f"{diagnostics.get('min_id', 0)} - {diagnostics.get('max_id', 0)}"
            },
            'efficiency_metrics': {
                'id_efficiency_percent': id_efficiency,
                'total_gaps': diagnostics.get('total_gaps', 0),
                'total_gap_size': diagnostics.get('total_gap_size', 0),
                'fragmentation_ratio': fragmentation_ratio
            },
            'content_analysis': {
                'unique_apps': diagnostics.get('unique_apps', 0),
                'unique_usernames': diagnostics.get('unique_usernames', 0),
                'unique_categories': diagnostics.get('unique_categories', 0),
                'total_secret_size_kb': round(diagnostics.get('total_secret_size', 0) / 1024, 2),
                'avg_secret_size': round(diagnostics.get('avg_secret_size', 0), 2)
            },
            'recent_activity': {
                'recent_entries': diagnostics.get('recent_entries', 0),
                'last_created': diagnostics.get('last_created'),
                'last_updated': diagnostics.get('last_updated')
            },
            'category_distribution': diagnostics.get('category_distribution', [])
        }

        return report

    def repair_database(self):
        """Comprehensive database repair and optimization with empty database handling"""
        repair_results = {
            'timestamp': self.get_current_timestamp(),
            'actions_taken': [],
            'issues_found': [],
            'optimizations_performed': []
        }

        try:
            # Commit any pending transaction before starting repairs
            self.conn.commit()

            # 1. Check for basic integrity
            cursor = self.execute_query("PRAGMA integrity_check")
            integrity_result = cursor.fetchone()[0]
            cursor.close()

            if integrity_result != "ok":
                repair_results['issues_found'].append(f"Integrity check failed: {integrity_result}")
                # Try to recover
                self.execute_query("PRAGMA wal_checkpoint(TRUNCATE)")
                repair_results['actions_taken'].append("Performed WAL checkpoint for recovery")
            else:
                repair_results['actions_taken'].append("Database integrity verified")

            # 2. Check for orphaned entries or inconsistencies
            cursor = self.execute_query("""
                SELECT COUNT(*) as orphaned_count 
                FROM secrets 
                WHERE app_name IS NULL OR app_name = '' OR secret IS NULL
            """)
            orphaned_count = cursor.fetchone()['orphaned_count']
            cursor.close()

            if orphaned_count > 0:
                repair_results['issues_found'].append(f"Found {orphaned_count} orphaned/invalid entries")
                # Remove orphaned entries
                cursor = self.execute_query("""
                    DELETE FROM secrets 
                    WHERE app_name IS NULL OR app_name = '' OR secret IS NULL
                """)
                repair_results['actions_taken'].append(f"Removed {cursor.rowcount} orphaned entries")
                cursor.close()

            # 3. Fix missing timestamps
            cursor = self.execute_query("""
                SELECT COUNT(*) as missing_timestamps 
                FROM secrets 
                WHERE created_at IS NULL OR updated_at IS NULL
            """)
            missing_timestamps = cursor.fetchone()['missing_timestamps']
            cursor.close()

            if missing_timestamps > 0:
                current_time = self.get_current_timestamp()
                cursor = self.execute_query("""
                    UPDATE secrets 
                    SET created_at = COALESCE(created_at, ?),
                        updated_at = COALESCE(updated_at, ?)
                    WHERE created_at IS NULL OR updated_at IS NULL
                """, (current_time, current_time))
                repair_results['actions_taken'].append(f"Fixed timestamps for {cursor.rowcount} entries")
                cursor.close()

            # 4. Check for duplicate app names (potential duplicates)
            cursor = self.execute_query("""
                SELECT app_name, COUNT(*) as count 
                FROM secrets 
                GROUP BY app_name 
                HAVING COUNT(*) > 1
            """)
            duplicates = cursor.fetchall()
            cursor.close()

            if duplicates:
                repair_results['issues_found'].append(f"Found {len(duplicates)} potential duplicate app names")
                for dup in duplicates:
                    repair_results['issues_found'].append(f"  - '{dup['app_name']}': {dup['count']} entries")

            # 5. Check if database is empty and reset sequence if needed
            cursor = self.execute_query("SELECT COUNT(*) as count FROM secrets")
            total_entries = cursor.fetchone()['count']
            cursor.close()

            # 6. Handle empty database sequence reset
            if total_entries == 0:
                # Reset the sqlite_sequence table for empty database
                cursor = self.execute_query("DELETE FROM sqlite_sequence WHERE name='secrets'")
                cursor.close()
                repair_results['actions_taken'].append("Reset sequence for empty database")
                repair_results['optimizations_performed'].append("Sequence reset completed")
            else:
                # Update database statistics for non-empty database
                self.conn.commit()
                self.execute_query("ANALYZE")
                repair_results['optimizations_performed'].append("Database statistics updated")

            # 7. Check and reset sequence if needed for fragmentation (handles its own transactions)
            if self.reset_sequence_if_needed():
                repair_results['actions_taken'].append("ID sequence reset to improve efficiency")
            else:
                # If no sequence reset, still vacuum
                self.vacuum_database()
                repair_results['optimizations_performed'].append("Database vacuum completed")

            # 8. Verify repair was successful
            cursor = self.execute_query("PRAGMA quick_check")
            quick_check = cursor.fetchone()[0]
            cursor.close()

            if quick_check == "ok":
                repair_results['actions_taken'].append("Final integrity check passed")
            else:
                repair_results['issues_found'].append(f"Final check issues: {quick_check}")

            # Add summary
            repair_results['summary'] = {
                'total_actions': len(repair_results['actions_taken']),
                'total_issues': len(repair_results['issues_found']),
                'total_optimizations': len(repair_results['optimizations_performed']),
                'status': 'success' if not repair_results['issues_found'] else 'issues_found'
            }

        except Exception as e:
            repair_results['issues_found'].append(f"Repair process error: {str(e)}")
            repair_results['summary'] = {
                'status': 'error',
                'error_message': str(e)
            }

        return repair_results


    def backup_database(self, backup_path=None):
        """Create a backup of the database"""
        import shutil
        from pathlib import Path

        try:
            if backup_path is None:
                backup_dir = Path("backups")
                backup_dir.mkdir(exist_ok=True)
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                backup_path = backup_dir / f"secrets_backup_{timestamp}.db"

            # Ensure we commit any pending changes
            self.conn.commit()

            # Create backup using SQLite backup API
            backup_conn = sqlite3.connect(backup_path)
            self.conn.backup(backup_conn)
            backup_conn.close()

            return {
                'success': True,
                'backup_path': str(backup_path),
                'backup_size': os.path.getsize(backup_path),
                'timestamp': self.get_current_timestamp()
            }

        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }


    def restore_database(self, backup_path):
        """Restore database from backup"""
        import shutil

        try:
            if not os.path.exists(backup_path):
                return {'success': False, 'error': 'Backup file not found'}

            # Close current connection
            self.conn.close()

            # Get current database path
            current_db_path = self.conn._original_path if hasattr(self.conn, '_original_path') else "../Db/secrets.db"

            # Create backup of current database before restore
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_")
            pre_restore_backup = f"{current_db_path}.{timestamp}pre_restore.bak"
            shutil.copy2(current_db_path, pre_restore_backup)

            # Restore from backup
            shutil.copy2(backup_path, current_db_path)

            # Reopen connection
            self.conn = sqlite3.connect(current_db_path)
            self.conn.row_factory = sqlite3.Row

            return {
                'success': True,
                'message': 'Database restored successfully',
                'pre_restore_backup': pre_restore_backup,
                'timestamp': self.get_current_timestamp()
            }

        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }


    def get_database_size_info(self):
        """Get detailed database size information"""
        try:
            cursor = self.execute_query("""
                SELECT 
                    name as table_name,
                    (SELECT COUNT(*) FROM secrets) as row_count,
                    (page_count * page_size) as size_bytes
                FROM 
                    sqlite_master,
                    pragma_page_count(name),
                    pragma_page_size(name)
                WHERE 
                    type = 'table' AND 
                    name = 'secrets'
            """)
            size_info = cursor.fetchone()
            cursor.close()

            if size_info:
                return {
                    'table_name': size_info['table_name'],
                    'row_count': size_info['row_count'],
                    'size_bytes': size_info['size_bytes'],
                    'size_mb': round(size_info['size_bytes'] / (1024 * 1024), 2)
                }
            return None

        except Exception as e:
            print(f"Error getting size info: {e}")
            return None

if __name__ == '__main__':
    db = DbOprtn("secrets.db")
    db.create_table()
    db.commit_n_close()
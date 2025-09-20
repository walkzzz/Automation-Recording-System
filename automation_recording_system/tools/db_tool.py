#!/usr/bin/env python3
"""
数据库管理工具
提供数据库管理的命令行接口
"""

import argparse
import sys
from pathlib import Path
from datetime import datetime

from ..database.database_manager import DatabaseManager
from ..database.migrations import run_migrations, get_migration_status
from ..utils.config import Config
from ..utils.logger import setup_logger


def init_database(args):
    """初始化数据库"""
    db_path = args.database or Config.DEFAULT_DATABASE_PATH
    
    print(f"初始化数据库: {db_path}")
    
    try:
        db_manager = DatabaseManager(str(db_path))
        db_manager.init_database()
        print("✅ 数据库初始化成功")
        
        # 显示数据库信息
        info = db_manager.get_database_info()
        print(f"数据库路径: {info['database_path']}")
        print(f"数据库大小: {info['database_size_mb']} MB")
        print(f"表数量: {len(info['tables'])}")
        
    except Exception as e:
        print(f"❌ 数据库初始化失败: {e}")
        return 1
    
    return 0


def show_info(args):
    """显示数据库信息"""
    db_path = args.database or Config.DEFAULT_DATABASE_PATH
    
    if not Path(db_path).exists():
        print(f"❌ 数据库文件不存在: {db_path}")
        return 1
    
    try:
        db_manager = DatabaseManager(str(db_path))
        info = db_manager.get_database_info()
        
        print("📊 数据库信息")
        print("=" * 40)
        print(f"路径: {info['database_path']}")
        print(f"大小: {info['database_size_mb']} MB ({info['database_size_bytes']} bytes)")
        print(f"版本: {info['version']}")
        print()
        
        print("📋 表信息")
        print("-" * 40)
        for table in info['tables']:
            count = info['table_counts'].get(table, 0)
            print(f"{table}: {count} 条记录")
        
    except Exception as e:
        print(f"❌ 获取数据库信息失败: {e}")
        return 1
    
    return 0


def list_sessions(args):
    """列出所有录制会话"""
    db_path = args.database or Config.DEFAULT_DATABASE_PATH
    
    if not Path(db_path).exists():
        print(f"❌ 数据库文件不存在: {db_path}")
        return 1
    
    try:
        db_manager = DatabaseManager(str(db_path))
        sessions = db_manager.get_sessions_summary()
        
        if not sessions:
            print("📝 没有找到录制会话")
            return 0
        
        print(f"📝 找到 {len(sessions)} 个录制会话")
        print("=" * 80)
        print(f"{'ID':<4} {'名称':<20} {'创建时间':<20} {'时长':<8} {'操作数':<8}")
        print("-" * 80)
        
        for session in sessions:
            created_at = datetime.fromisoformat(session['created_at']).strftime('%Y-%m-%d %H:%M')
            duration_str = f"{session['duration']}s"
            
            print(f"{session['id']:<4} {session['name'][:20]:<20} {created_at:<20} "
                  f"{duration_str:<8} {session['action_count']:<8}")
        
    except Exception as e:
        print(f"❌ 列出会话失败: {e}")
        return 1
    
    return 0


def show_migration_status(args):
    """显示迁移状态"""
    db_path = args.database or Config.DEFAULT_DATABASE_PATH
    
    if not Path(db_path).exists():
        print(f"❌ 数据库文件不存在: {db_path}")
        return 1
    
    try:
        import sqlite3
        with sqlite3.connect(str(db_path)) as conn:
            conn.row_factory = sqlite3.Row
            status = get_migration_status(conn)
        
        print("🔄 数据库迁移状态")
        print("=" * 40)
        print(f"当前版本: {status['current_version']}")
        print(f"目标版本: {status['target_version']}")
        print(f"需要迁移: {'是' if status['needs_migration'] else '否'}")
        print()
        
        print("📋 可用迁移")
        print("-" * 40)
        for migration in status['available_migrations']:
            status_str = "✅ 已应用" if migration['applied'] else "⏳ 未应用"
            print(f"版本 {migration['version']}: {migration['description']} - {status_str}")
        
    except Exception as e:
        print(f"❌ 获取迁移状态失败: {e}")
        return 1
    
    return 0


def run_migration(args):
    """运行数据库迁移"""
    db_path = args.database or Config.DEFAULT_DATABASE_PATH
    target_version = args.version
    
    if not Path(db_path).exists():
        print(f"❌ 数据库文件不存在: {db_path}")
        return 1
    
    try:
        import sqlite3
        with sqlite3.connect(str(db_path)) as conn:
            conn.row_factory = sqlite3.Row
            
            print(f"🔄 运行数据库迁移到版本 {target_version or '最新'}")
            run_migrations(conn, target_version)
            print("✅ 迁移完成")
        
    except Exception as e:
        print(f"❌ 迁移失败: {e}")
        return 1
    
    return 0


def backup_database(args):
    """备份数据库"""
    db_path = args.database or Config.DEFAULT_DATABASE_PATH
    backup_path = args.backup_path
    
    if not Path(db_path).exists():
        print(f"❌ 数据库文件不存在: {db_path}")
        return 1
    
    try:
        db_manager = DatabaseManager(str(db_path))
        db_manager.backup_database(backup_path)
        print(f"✅ 数据库备份完成: {backup_path}")
        
    except Exception as e:
        print(f"❌ 备份失败: {e}")
        return 1
    
    return 0


def restore_database(args):
    """恢复数据库"""
    db_path = args.database or Config.DEFAULT_DATABASE_PATH
    backup_path = args.backup_path
    
    if not Path(backup_path).exists():
        print(f"❌ 备份文件不存在: {backup_path}")
        return 1
    
    try:
        db_manager = DatabaseManager(str(db_path))
        db_manager.restore_database(backup_path)
        print(f"✅ 数据库恢复完成: {backup_path}")
        
    except Exception as e:
        print(f"❌ 恢复失败: {e}")
        return 1
    
    return 0


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description="自动化录制系统数据库管理工具",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    
    parser.add_argument(
        '--database', '-d',
        help=f"数据库文件路径 (默认: {Config.DEFAULT_DATABASE_PATH})"
    )
    
    subparsers = parser.add_subparsers(dest='command', help='可用命令')
    
    # 初始化命令
    init_parser = subparsers.add_parser('init', help='初始化数据库')
    
    # 信息命令
    info_parser = subparsers.add_parser('info', help='显示数据库信息')
    
    # 列出会话命令
    list_parser = subparsers.add_parser('list', help='列出所有录制会话')
    
    # 迁移状态命令
    migration_status_parser = subparsers.add_parser('migration-status', help='显示迁移状态')
    
    # 运行迁移命令
    migrate_parser = subparsers.add_parser('migrate', help='运行数据库迁移')
    migrate_parser.add_argument('--version', type=int, help='目标版本 (默认: 最新版本)')
    
    # 备份命令
    backup_parser = subparsers.add_parser('backup', help='备份数据库')
    backup_parser.add_argument('backup_path', help='备份文件路径')
    
    # 恢复命令
    restore_parser = subparsers.add_parser('restore', help='从备份恢复数据库')
    restore_parser.add_argument('backup_path', help='备份文件路径')
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return 1
    
    # 设置日志
    setup_logger(console_output=True)
    
    # 执行命令
    commands = {
        'init': init_database,
        'info': show_info,
        'list': list_sessions,
        'migration-status': show_migration_status,
        'migrate': run_migration,
        'backup': backup_database,
        'restore': restore_database,
    }
    
    command_func = commands.get(args.command)
    if command_func:
        return command_func(args)
    else:
        print(f"❌ 未知命令: {args.command}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
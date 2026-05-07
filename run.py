#!/usr/bin/env python3
"""
ReadVault Application Entry Point.

Starts the Flask development server for the ReadVault application.
"""

import os
import sys

# Add the project root to the Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from readvault.app import create_app

app = create_app()

if __name__ == '__main__':
    # Get configuration from environment variables
    host = os.environ.get('HOST', '0.0.0.0')
    port = int(os.environ.get('PORT', '5000'))
    debug = os.environ.get('DEBUG', 'false').lower() == 'true'

    print('')
    print('  ╔══════════════════════════════════════╗')
    print('  ║          ReadVault v1.0.0           ║')
    print('  ║   Your Personal Read-It-Later App   ║')
    print('  ╠══════════════════════════════════════╣')
    print(f'  ║  Server: http://{host}:{port}            ║')
    print(f'  ║  Debug:  {str(debug):<27s} ║')
    print('  ╚══════════════════════════════════════╝')
    print('')

    app.run(host=host, port=port, debug=debug)

{
    'name': 'JG University Hackathon Module',
    'version': '20.0.1.0.0',
    'summary': 'Odoo 20 Virtual Hackathon Project',
    'description': """
        Basic Odoo 20 module structure for
        JG University Virtual Hackathon 2027.
    """,
    'category': 'Services',
    'author': 'JG University Hackathon Team',
    'license': 'LGPL-3',
    'depends': ['base', 'web'],
    'data': [
        'security/ir.access.csv',
        'data/appointment_sequence.xml',
        'data/grooming_sequence.xml',
        'data/dashboard_action.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'hackathon_module/static/src/xml/dashboard.xml',
            'hackathon_module/static/src/js/dashboard.js',
            'hackathon_module/static/src/css/dashboard.scss',
        ],
    },
    'installable': True,
    'application': True,
}

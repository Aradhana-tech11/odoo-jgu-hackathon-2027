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
        'views/pawly_dashboard.xml',
        'views/pawly_menu.xml',
    ],

    'assets': {
        'web.assets_backend': [
            'hackathon_module/static/src/dashboard/js/dashboard.js',
            'hackathon_module/static/src/dashboard/xml/dashboard.xml',
            'hackathon_module/static/src/dashboard/css/dashboard.scss',
        ],
    },

    'installable': True,
    'application': True,
}

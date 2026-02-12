"""
maps where one address in source processor maps to a single processor
"""

ONE_ONE_MAPS = [
    {
        "ref_processor": "pendlesy_hwhype_999",
        "src_processor": "hwhype_999",
        "src_addy": "0x66616297801127ea586A7A87ce9715d374C57f7e",
        "point_col": "hwhype_invariant",
    },
    {
        "ref_processor": "pendlelp_hwhype_20261218_999",
        "src_processor": "pendlesy_hwhype_999",
        "src_addy": "0xa4517e4B96d0923122B407A6F0B3f58D5EF87A61",
        "point_col": "hwhype_invariant",
        "ref_ignore_addys": [
            "0xDAe38aE946F95206d9b687d7d53b2856379A21c0",  # penpie proxy
            "0x18C61629E6CBAdB85c29ba7993f251b3EbE2B356",  # eqb proxy
        ],
    },
    {
        "ref_processor": "pendleyt_hwhype_20261218_999",
        "src_processor": "pendlesy_hwhype_999",
        "src_addy": "0x7B01D7d2c151088B038B7037Df5f5516fD4B698d",
        "point_col": "hwhype_invariant",
    },
    {
        "ref_processor": "upheaval_hwhype_khype_500_999",
        "src_processor": "hwhype_999",
        "src_addy": "0xE3E99a283668812026C243FF42e624ef172E21a9",
        "point_col": "hwhype_invariant",
    },
    {
        "ref_processor": "pendlelp_hwhype_20260626_999",
        "src_processor": "pendlesy_hwhype_999",
        "src_addy": "0x689c1e47619d03B4E86C18494f95E6E37a881dE3",
        "point_col": "hwhype_invariant",
        "ref_ignore_addys": [
            "0xDAe38aE946F95206d9b687d7d53b2856379A21c0",  # penpie proxy
            "0x18C61629E6CBAdB85c29ba7993f251b3EbE2B356",  # eqb proxy
        ],
    },
    {
        "ref_processor": "pendleyt_hwhype_20260626_999",
        "src_processor": "pendlesy_hwhype_999",
        "src_addy": "0xdDC729cD89C0449F60Adb009De19e7238aE6C377",
        "point_col": "hwhype_invariant",
    },
    {
        "ref_processor": "curve_whype_hwype_999",
        "src_processor": "hwhype_999",
        "src_addy": "0x0FEE6f85d29d04717797dAe639ad8395B25756c3",
        "point_col": "hwhype_invariant",
    },
]

"""
maps where one address in source processor maps to a single processor
"""

ONE_ONE_MAPS = [
    {
        "src_processor": "hwhlp_999",
        "ref_processor": "pendlesy_hwhlp_999",
        "src_addy": "0xc3bc221de037908Fd24c79602b731df848b12157",
        "point_col": "hwhlp_invariant",
    },
    {
        "ref_processor": "pendlesy_hwhlp_1",
        "src_processor": "hwhlp_1",
        "src_addy": "0x86F6817C22a14393550B135710eA58F311E457Ed",
        "point_col": "hwhlp_invariant",
    },
    {
        "ref_processor": "pendlesy_hwhype_999",
        "src_processor": "hwhype_999",
        "src_addy": "0x66616297801127ea586A7A87ce9715d374C57f7e",
        "point_col": "hwhype_invariant",
    },
    {
        "ref_processor": "pendlelp_hwhlp_20260925_1",
        "src_processor": "pendlesy_hwhlp_1",
        "src_addy": "0x71d4a6bAc0FE7210309b6A3807cf2BaD13d7C1E1",
        "point_col": "hwhlp_invariant",
        "ref_ignore_addys": [
            "0x6E799758CEE75DAe3d84e09D40dc416eCf713652",  # penpie proxy
            "0x64627901dAdb46eD7f275fD4FC87d086cfF1e6E3",  # eqb proxy
        ],
    },
    {
        "ref_processor": "pendleyt_hwhlp_20260925_1",
        "src_processor": "pendlesy_hwhlp_1",
        "src_addy": "0x2974797BdD13d94F5B68D44b2b1267cb79795188",
        "point_col": "hwhlp_invariant",
    },
    {
        "ref_processor": "pendlelp_hwhlp_20251218_1",
        "src_processor": "pendlesy_hwhlp_1",
        "src_addy": "0xE5C04b27476a71803fed99A0914a2fc5C37e4cf6",
        "point_col": "hwhlp_invariant",
        "ref_ignore_addys": [
            "0x6E799758CEE75DAe3d84e09D40dc416eCf713652",  # penpie proxy
            "0x64627901dAdb46eD7f275fD4FC87d086cfF1e6E3",  # eqb proxy
        ],
    },
    {
        "ref_processor": "pendleyt_hwhlp_20251218_1",
        "src_processor": "pendlesy_hwhlp_1",
        "src_addy": "0x07f455484aaE91A490E8a37da281e10ce9f46bbC",
        "point_col": "hwhlp_invariant",
    },
    {
        "ref_processor": "pendlelp_hwhlp_20261218_999",
        "src_processor": "pendlesy_hwhlp_999",
        "src_addy": "0x905A911E627EcCc7A0Ee3A30bb4f7e98501A1fB1",
        "point_col": "hwhlp_invariant",
        "ref_ignore_addys": [
            "0xDAe38aE946F95206d9b687d7d53b2856379A21c0",  # penpie proxy
            "0x18C61629E6CBAdB85c29ba7993f251b3EbE2B356",  # eqb proxy
        ],
    },
    {
        "ref_processor": "pendleyt_hwhlp_20261218_999",
        "src_processor": "pendlesy_hwhlp_999",
        "src_addy": "0xC7A567cB16D863B069212cA8Df1797b6aF7b2342",
        "point_col": "hwhlp_invariant",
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
        "ref_processor": "bal_usdt0_hwhlp_999",
        "src_processor": "hwhlp_999",
        "src_addy": "0xbA1333333333a1BA1108E8412f11850A5C319bA9",
        "point_col": "hwhlp_invariant",
    },
    {
        "ref_processor": "curve_hwhlp_usdhl_999",
        "src_processor": "hwhlp_999",
        "src_addy": "0x9C90921aD69069f386488321B95E25bF7f0310A7",
        "point_col": "hwhlp_invariant",
    },
    {
        "ref_processor": "curve_usdxl_usdhl_hwhlp_999",
        "src_processor": "hwhlp_999",
        "src_addy": "0x0A591a85cbB6d8c1C07DEAf2E3ff241b9ea698f7",
        "point_col": "hwhlp_invariant",
        "ref_ignore_addys": [
            "0x6eCD68Ec900ca02C5ee243124cc0626600E0f796",  # gauge
        ],
    },
    {
        "ref_processor": "curve_usde_usdt0_hwhlp_999",
        "src_processor": "hwhlp_999",
        "src_addy": "0x69F3ac26f615A3517C8193D7D3faF18BB9F22775",
        "point_col": "hwhlp_invariant",
    },
    {
        "ref_processor": "euler_col_hwhlp_1",
        "src_processor": "hwhlp_1",
        "src_addy": "0x4f36Bebf5dDb4b804F9C72644aEe82BAd165BFfc",
        "point_col": "hwhlp_invariant",
    },
    {
        "ref_processor": "hypurr_hwhlp_usdhl_999",
        "src_processor": "hwhlp_999",
        "src_addy": "0xe8648B00570B5562488d8324c98242EE8FB1A35F",
        "point_col": "hwhlp_invariant",
    },
    {
        "ref_processor": "hypurr_hwhlp_usdt0_999",
        "src_processor": "hwhlp_999",
        "src_addy": "0x2c910F67DbF81099e6f8e126E7265d7595DC20aD",
        "point_col": "hwhlp_invariant",
    },
    {
        "ref_processor": "hydrive_col_hwhlp_999",
        "src_processor": "hwhlp_999",
        "src_addy": "0x9f7DF956f320Bb1626b15066eac946A30dfC5Fe4",
        "point_col": "hwhlp_invariant",
    },
    {
        "ref_processor": "ultrasolid_hwhlp_usdt0_100_999",
        "src_processor": "hwhlp_999",
        "src_addy": "0x4743FB9417104D6CB2D82564c3884C6a26Dc565e",
        "point_col": "hwhlp_invariant",
    },
    {
        "ref_processor": "projectx_hwhlp_usdt0_500_999",
        "src_processor": "hwhlp_999",
        "src_addy": "0x56EDd1F6c58d1C7839D6eDc0B2FBcC54068F1331",
        "point_col": "hwhlp_invariant",
    },
    {
        "ref_processor": "kittenswap_hwhlp_usdt0_999",
        "src_processor": "hwhlp_999",
        "src_addy": "0x3cE9df108bAC70e894742D414dbB85170d60ce82",
        "point_col": "hwhlp_invariant",
    },
    {
        "ref_processor": "projectx_hwusd_usdt0_200_999",
        "src_processor": "hwusd_999",
        "src_addy": "0xAA9B4DaD571Df8D7441DE39fff3Bd8cadcc6a8d3",
        "point_col": "hwusd_invariant",
    },
    {
        "ref_processor": "upheaval_hwhype_khype_500_999",
        "src_processor": "hwhype_999",
        "src_addy": "0xE3E99a283668812026C243FF42e624ef172E21a9",
        "point_col": "hwhype_invariant",
    },
    {
        "ref_processor": "bunni_hwhlp_usdt_1",
        "src_processor": "hwhlp_1",
        "src_addy": "0x000000000004444c5dc75cB358380D2e3dE08A90",
        "point_col": "hwhlp_invariant",
    },
]

ONE_MANY_MAPS = [
    {
        "ref_name": "morpho_999",
        "ref_processors": [
            "felix_hwhlp_usdt0_999",
            "felix_hwhlp_usdhl_999",
            "hystable_hwhlp_ush_999",
            "hystable_hwhlp_usdt0_999",
            "hystable_hwhlp_usde_999",
        ],
        "src_processor": "hwhlp_999",
        "src_addy": "0x68e37dE8d93d3496ae143F2E900490f6280C57cD",
        "point_col": "hwhlp_invariant",
    }
]

import polars as pl

hyperscan_contract_list = (
    pl.read_csv("cache/data/4_hyperscan_contracts.csv", infer_schema_length=0)
    .select("contract_address")
    .to_series()
    .to_list()
)

ignore_contract_list = hyperscan_contract_list + [
    "0x77930A9cd3Db2A9e49f730Db8743bece140260C9",  # hyperbeat hbusdt redeeemer
    "0x96C6cBB6251Ee1c257b2162ca0f39AA5Fa44B1FB",  # hbHYPE
    "0x1605A4a1Ca9757978f504F69C48a7ee06613cA43",  # Liquidity Token
    "0x4Fe93ebC4Ce6Ae4f81601cC7Ce7139023919E003",  # Enso Shortcuts
    "0x6Ec7612828B776cC746fe0Ee5381CC93878844f7",  # GlueX Router
    "0xf70da97812CB96acDF810712Aa562db8dfA3dbEF",  # Relay Solver
    "0x60D9Df3C68eAE778C36d93b688FDB5a2A363cCbF",  # hbUSDT EOA
    "0xa522572cF63E6CeEd49Db6C77Cd9Ec76c1d47d09",  # hydrive usdt0 primary
    "0x20000000000000000000000000000000000000eB",  # USDe core<>evm bridge
    "0xf89d7b9c864f589bbF53a82105107622B35EaA40",  # ByBit
    "0x6eDA206207c09e5428F281761DdC0D300851fBC8",  # NFT manager
    "0x69D57B9D705eaD73a5d2f2476C30c55bD755cc2F",  # Algebra NFTs
    "0x6E4141d33021b52C91c28608403db4A0FFB50Ec6",  # some router
    "0x167101B7994c1c206B5A20A401b1F771EDbE988f",  # hydrive usde primary
    "0xC898a5cbDb81F260bd5306D9F9B9A893D0FdF042",  # hyperbeat hbusdt redeeemer
    "0x4790ce14A6c8717F449777D6965b87BB5FfAC5A2",  # another router
    "0x555CE236C0220695b68341bc48C68d52210cC35b",  # debridge related
    "0x23F766258103a85e239037Aa047aF7fb72B17E9C",  # liquidity book
    "0xbedFAC7488DCcAAFdD66d1D7D56349780Fe0477e",  # gluex router related
    "0x40f778df08c5cad9d920445b43C2808179A479cA",  # liquidity book related
    "0xb3C859c519052eb5111c321Db1114ae006837F4C",  # kinetiq vk earn solver
    "0x170100a288dc3d7e83fea20441F98166B15b6dF0",  # another router
    "0xA493949bC4bA71625b071c492Dec6bcD446c75Ac",  # router
    "0xf43F32ED08123c8fc44519E3aFAac9c86A546Db3",  # hyperbeat vlp
    "0x1989611c9d36a44170C6864d4673D1C16f753a73",  # hbusdt related
    "0x57FC55dFF8CeCa86EE94a6bF255af2f0ED90eB9e",  # SY khype
    "0x6D99e7f6747AF2cDbB5164b6DD50e40D4fDe1e77",  # hyperswap router
    "0x5fbD1B5AA82d09359C05428647871fe9aDd3F411",  # some dex or pool or router
    "0x9ea4459c8DefBF561495d95414b9CF1E2242a3E2",  # algebra nft position
    "0x486EC4dda7fEB9871eEF0d6ccc0D79dD3f7af7a4",  # ramsess nft manager
    "0x4f4b84b42059E8CaabB211Aa8F02A9cab53A6c4e",  # another dex
    "0xc657e530019E91E267D97660E80C1F66e7D1AFeA",  # hypercat nft manager
    "0x25ea22D2491Ab0a4D230A89BA42Ae81FFfc61C57",  # another uni v3 pool
    "0x24a44f1dc25540c62c1196FfC297dFC951C91aB4",  # opyn
    "0xF47CB913cc80096F84a6Ced24e1ccd047c954cBE",  # hbeat liqhyper redeem
    "0x462B95575cb2D56de9d1aAaAAb452279B058Aa06",  # redeem vlp
    "0xBfd0b103A49fAf426F36864d19F5d871BF411a5A",  # felix vault
    "0xdF7feAADA36cf687962B286661A8b68CCA17E0f7",  # hyperbeat lst vault
    "0x1f95EDec4cc064ab78C2223Bb18df9390b9deb95",  # liq book token
    "0xD317d8Bf73fCB1758bAA772819163B452D6e2b01",  # hyperbeat deposit
    "0xcD25A8404f136E762c5c18285223815BC3407f24",  # hypurrfi repayer
    "0x5beE90c94460149C7305357272E5FDbC80116354",  # hyperbeat vlp deposit
    "0xeF4fB24aD0916217251F553c0596F8Edc630EB66",  # debridge dln source
    "0xd4F480965D2347d421F1bEC7F545682E5Ec2151D",  # pendle swap
    "0x1Da7920cA7f9ee28D481BC439dccfED09F52a237",  # dn hype deposit
    "0x7464596747655e1D3715104D00C5cD01Db8631e3",  # gluex executor
    "0xb86740605118F50f4af9A97D3dA11cdEBa300d05",  # lifi permit2 proxy
    "0x3c1403335d0ca7d0A73c9E775B25514537C2b809",  # uni v3 pool
    "0x5B8AFa572f6827B93a02e851c4e30D98C76d4c91",  # ramses pool
    "0x07B93B6766A40Df8C96440DC55708ca997229872",  # looks like a router
    "0xFC1286EeddF81d6955eDAd5C8D99B8Aa32F3D2AA",  # hyperbeat liq hype deposit
    "0x3CF44Ef1500C1d559c8e81dfFD6Baeb0966b2712",  # another ramses pool
    "0x90C65AF030096af36A637eCd9cEb93155B38f444",  # hyperlend related
    "0xC2a4e0ECfBF151887EA4AD02f0b4b591BF93302e",  # hyperevm settler
    "0x1f5635d4981F2E90c58C8E19582f22c0a46227bB",  # hyperbeat lsthype
    "0x3ADBA296C54a0D2d6E0387fF42fAdf09532b646B",  # nft trading
    "0x950F44e0E7C81306E36a203b7640034e2D0D2a82",  # hyperwave atomic withdrawal
    "0xa1e44F4a1fC928c006e1CA9E4FB033cde6e052A1",  # liquidity book
    "0x948c975ce359307337A229F1E76577BC0A20088E",  # liquidity book
    
    "0x2222222222222222222222222222222222222222",  # core bridge
    "0x888888888889758F76e7103c6CbF23ABbF58F946",  # pendle router
    "0x8C826F795466E39acbfF1BB4eEeB759609377ba1",  # gasdotzip
    "0xf8deEFa84b87b9702474b2D198bb8d21FA03Cd2D",  # lhype
    "0x744489Ee3d540777A66f2cf297479745e0852f7A",  # liquidswap router
    "0x91604F590d66Ace8975eeD6bd16cf55647d1C499",  # likely cex
    "0xfE55BFEaEAaE09caB67Cc736791B002f45Dae100",  # hl names minter
    "0xFc318cA3c6f4A6d36798971b006D2D54d0A98436",  # new hl names minter
    "0xD4AD13fd4F42D3f2e0945fAa7A18dd043b3f9Fb0",  # router
    "0x34B2B0DE7d288e79bbcfCEe6C2a222dAe25fF88D",  # sentiment usdt0
    "0xf3994B10d0E3153D99647a6Fe296102d2d6EadAF",  # kitten vamm
    "0xA2918c869e352ADdd5b1f9f12cDe5672B23f139d",  # valantis helper 
    "0x9F92b2706c643ae6FDF2e9ca472f0E48497385f1",  # open ocean
    "0x2B5F704aB7061FB4DBfc5876B024F4BDB2f5E8b6",  # open ocean
    "0x91BE6157EF03dA7FCb52CaeB8862EF259822cD6E",  # router
    
    "0x9015cfE99fee5a2F5a01C2C6b89393Bb166D6DBB",  # massive sybil
]

Configuration = {
    "Simulation": {
        "Seed": 555, "SimulationWindow": (2021, 2026), "Days": ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"),

        # Ladder: Engines [IA, IB, IC, M12, IOH, POH] | Wagons [SchA, SchB, IOH, POH] | Elements: [Shop Downtime (Weeks), Hazard Weight (Sums to 1)]
        "Ladder": {"Engines": ((0.15, 0.10), (0.30, 0.15), (0.45, 0.15), (1.0, 0.20), (3.0, 0.20), (5.0, 0.20)), "Wagons":  ((0.04, 0.20), (0.08, 0.20), (0.75, 0.30), (1.5, 0.30))},

        # Noise: Weather [Rain, Temperature: Stationary σ] | Persistence [Rain, Temperature: Weekly AR(1) φ] | Demand [Stationary σ, Weekly AR(1) φ]
        "Noise": {"Weather": (0.60, 0.08), "Persistence": (0.65, 0.70), "Demand": (0.08, 0.95)},

        # Reliability: MTTR [Engines, Rakes] (Weeks Out of Service per Unplanned Failure)
        "MTTR": (1.0, 0.5),

        # Passenger: Wagon Designs Counted in Passengers (Capacity)
        "Passenger": ("EMU", "ICF", "LHB", "VB16"),

        # Freight: Share [Goods : Passenger Weekly Runs] | Hops [Max Stations Walked] | Lead [Min, Max Km] | SF [Fraction of Section Speed] | HS [Mean Km Between Halts] | Detention [Min, Max Minutes per Halt] | Cycle [Days a Rake Is Occupied per Run]
        "Freight": {"Share": 0.30, "Hops": 96, "Lead": (200.0, 1000.0), "SF": 0.6, "HS": 40.0, "Detention": (15.0, 120.0), "Cycle": 2.6},

        # Sorted: Engines [Alphabetical by Class] [WAG12B, WAG7, WAG9, WAP5, WAP7, WDG4G] | Elements: [RoadSeries]
        "Engines": (60001, 27001, 31001, 30001, 45001, 12001),

        # Sorted: Segments [Alphabetical by Group] [A, B, C, D, D-Spl, E] | Elements: [SpeedLimit]
        "Segments": (160, 130, 100, 100, 110, 80),

        # Sorted: Stations [Alphabetical by Category] [HG-1, HG-2, HG-3, NSG-1, NSG-2, NSG-3, NSG-4, NSG-5, NSG-6, SG-1, SG-2, SG-3] | Elements: [LoopLines]
        "Stations": (0, 0, 0, 8, 6, 5, 4, 3, 2, 4, 3, 2),

        # Sorted: Wagons [Alphabetical by Design] [BCACBM, BCN, BLC, BOXN, BOXNHL, BRN, BTPN, BVM, EMU, ICF, LHB, VB16] | Elements: [Length, MPS, Axles, MaxAxleLoad, TareWeightAC, TareWeightNAC, HotelLoadAC, HotelLoadCC, HotelLoadNAC]
        "Wagons": ((23.55, 95, 4, 12.80, 35.70, 35.70, 0, 0, 0), (15.10, 100, 4, 20.32, 25.54, 25.54, 0, 0, 0), (13.62, 100, 4, 20.32, 19.10, 19.10, 0, 0, 0), (10.71, 100, 4, 20.32, 22.50, 22.50, 0, 0, 0), (10.96, 100, 4, 22.90, 20.60, 20.60, 0, 0, 0), (14.64, 100, 4, 20.32, 23.50, 23.50, 0, 0, 0),
            (12.42, 80, 4, 20.32, 23.40, 23.40, 0, 0, 0), (14.00, 100, 4, 16.00, 23.90, 23.90, 0, 0, 0), (20.92, 105, 4, 16.00, 60.00, 33.60, 0, 0, 0), (22.28, 110, 4, 16.25, 45.00, 43.00, -50, -15, 0), (24.00, 160, 4, 16.25, 42.00, 39.00, -50, -50, 0), (23.00, 160, 4, 17.00, 45.00, 45.00, 0, 0, 0)),

        # Sorted: TrainTypes [Alphabetically by Train Type] # ["AC EXPRESS", "AC SUPERFAST", "AMRIT BHARAT", "ANTYODAYA", "AUTO CARRIER", "CEMENT COVERED RAKE", "COAL OPEN RAKE", "DEMU", "DOUBLE DECKER", "DOUBLE STACK CONTAINER", "DURONTO", "EMU", "FERTILIZER COVERED RAKE", "FOOD GRAIN COVERED RAKE", "GARIB RATH", "HOPPER RAKE", "HUMSAFAR", "HYDERABAD SUBURBAN", "IRON ORE RAKE", "JAN SHATABDI", "MAIL", "MEMU", "PARCEL VAN", "PASSENGER", "PETROLEUM TANKER", "RAJDHANI", "SAMPARK KRANTI", "SHATABDI", "STANDARD CONTAINER", "STEEL COIL FLATBED", "SUPERFAST", "TEJAS", "TIME TABLED PARCEL EXPRESS", "VANDE BHARAT"]
        "EngineMappings": {
            "NominatedPower": ("WAP7", "WAP7", "WAP7", "WAP7", "WDG4G", "WAG7", "WAG12B", "", "WAP7", "WAG12B", "WAP7", "", "WAG9", "WAG7", "WAP7", "WAG12B", "WAP7", "", "WAG12B", "WAP7", "WAP7", "", "WAP7", "WAP7", "WAG9", "WAP7", "WAP7", "WAP5", "WAG9", "WAG9", "WAP7", "WAP5", "WAP7", ""),
            "TractionCount": (1, 1, 2, 1, 1, 1, 1, 0, 1, 1, 1, 0, 1, 1, 1, 1, 1, 0, 1, 1, 1, 0, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0)},

        "Services": {
            # Sorted: ServiceNames [Alphabetically by Service Name]
            "Names": ("FreightAgriculturalBulk", "FreightAutomobile", "FreightDepartmental", "FreightIndustrialBulk", "FreightIndustrialMetals", "FreightIntermodal", "FreightMineralBulk", "FreightParcelSpecial", "FreightPetroleumTanker", "FreightRollOnRollOff", "HillRailway", "LocalPassenger", "MailExpress", "PremiumExpress", "StrategicMilitary", "Suburban"),
            # Sorted: Priorities [Alphabetically by Service-Name] [FreightAgriculturalBulk, FreightAutomobile, FreightDepartmental, FreightIndustrialBulk, FreightIndustrialMetals, FreightIntermodal, FreightMineralBulk, FreightParcelSpecial, FreightPetroleumTanker, FreightRollOnRollOff, HillRailway, LocalPassenger, MailExpress, PremiumExpress, StrategicMilitary, Suburban]
            "Priorities": (5, 4, 7, 5, 5, 3, 5, 3, 6, 6, 6, 5, 1, 0, 6, 4),
            # Sorted: TrainTypes [Alphabetically by Train Type]
            "TrainServices": ("MailExpress", "MailExpress", "MailExpress", "LocalPassenger", "FreightAutomobile", "FreightIndustrialBulk", "FreightMineralBulk", "LocalPassenger", "MailExpress", "FreightIntermodal", "PremiumExpress", "Suburban", "FreightIndustrialBulk", "FreightAgriculturalBulk", "MailExpress", "FreightMineralBulk", "MailExpress", "Suburban", "FreightMineralBulk", "MailExpress", "MailExpress", "Suburban", "FreightParcelSpecial", "LocalPassenger", "FreightPetroleumTanker", "PremiumExpress", "MailExpress", "PremiumExpress", "FreightIntermodal", "FreightIndustrialMetals", "MailExpress", "PremiumExpress", "FreightParcelSpecial", "PremiumExpress"),
            # Sorted: TrainTypes [Alphabetically by Train Type]
            "TrainTypes": ("AC EXPRESS", "AC SUPERFAST", "AMRIT BHARAT", "ANTYODAYA", "AUTO CARRIER", "CEMENT COVERED RAKE", "COAL OPEN RAKE", "DEMU", "DOUBLE DECKER", "DOUBLE STACK CONTAINER", "DURONTO", "EMU", "FERTILIZER COVERED RAKE", "FOOD GRAIN COVERED RAKE", "GARIB RATH", "HOPPER RAKE", "HUMSAFAR", "HYDERABAD SUBURBAN", "IRON ORE RAKE", "JAN SHATABDI", "MAIL", "MEMU", "PARCEL VAN", "PASSENGER", "PETROLEUM TANKER", "RAJDHANI", "SAMPARK KRANTI", "SHATABDI", "STANDARD CONTAINER", "STEEL COIL FLATBED", "SUPERFAST", "TEJAS", "TIME TABLED PARCEL EXPRESS", "VANDE BHARAT")},

        "Market": {
            "Traffic": {
                # Sorted: Stations [Alphabetical by Category] [HG-1, HG-2, HG-3, NSG-1, NSG-2, NSG-3, NSG-4, NSG-5, NSG-6, SG-1, SG-2, SG-3] | Elements: [Min Multiplier, Max Multiplier]
                "Stations": ((0.35, 0.65), (0.20, 0.40), (0.08, 0.22), (2.10, 2.90), (1.70, 2.30), (1.35, 1.85), (1.10, 1.50), (0.80, 1.20), (0.60, 0.90), (1.50, 2.10), (1.15, 1.65), (0.70, 1.10)),
                # Sorted: TrainTypes [Alphabetically by Train Type]
                "Trains": ((0.65, 0.90), (0.68, 0.92), (0.72, 0.95), (0.75, 0.98), (0.70, 0.95), (0.88, 1.00), (0.90, 1.00), (0.55, 0.80), (0.70, 0.92), (0.88, 1.00), (0.72, 0.95), (0.60, 0.85), (0.88, 1.00), (0.88, 1.00), (0.72, 0.95), (0.88, 1.00), (0.72, 0.95), (0.60, 0.85), (0.92, 1.00), (0.68, 0.90), (0.65, 0.88), (0.58, 0.82), (0.70, 0.95), (0.62, 0.85), (0.90, 1.00), (0.75, 0.95), (0.70, 0.92), (0.72, 0.95), (0.85, 1.00), (0.88, 1.00), (0.68, 0.90), (0.75, 0.95), (0.72, 0.95), (0.75, 0.95)),
            },

            "Haulage": {
                # Engines [Alphabetical by Class] [WAG12B, WAG7, WAG9, WAP5, WAP7, WDG4G] | Elements: [Stabling Rate, SEKC (₹ per Engine-KM), Turnaround Index, Holding Share]
                "Engines": ((0.5, 283.36, 8.0, 0.22), (0.3, 197.8, 7.0, 0.12), (0.2, 241.96, 9.0, 0.38), (0.6, 520.2, 16.0, 0.03), (0.6, 530.4, 14.0, 0.21), (0.4, 271.4, 8.0, 0.04)),
                # Wagons [Alphabetical by Class] [BAFRDR, BCACBM, BCNAHS, BCNHL, BFNS, BLC, BOBRN, BOBYN, BOXNHL, BOXNS, BRNA, BTFLN, BVZI, DPC, DPTC, DTC, GS, GSLR, LFCZAC, LGS, LVPH, LWACCN, LWACCNE, LWACCW, LWCBAC, LWCTZAC, LWCZDAC, LWFAC, LWFCWAC, LWFCZAC, LWLRRM, LWSCN, LWSCZA, LWSCZAC, LWSLRD, NMGHS, TC, TCC, TECC, VPH, VPU, WGACCN, WGACCW, WGCBAC, WGFAC, WGFCWAC, WGSCN, WGSCZ, WGSCZAC, WLLRM] | Elements: [Detention Rate, SWKC (₹ per Wagon-KM), Turnaround Index, Holding Share]
                "Wagons": ((3.5,1.5,1.2,0.045),(3.5,1.5,1.2,0.025),(3.8,1.4,1.2,0.037),(3.8,1.5,1.2,0.037),(3.5,1.5,1.2,0.033),(4.0,2.0,1.6,0.045),(3.2,1.2,1.4,0.045),(3.6,1.6,1.4,0.045),(4.0,2.0,1.3,0.209),(4.5,2.2,1.3,0.209), (3.5,1.2,1.2,0.033),(2.8,1.2,0.9,0.066),(0.6,0.15,1.0,0.033),(1.0,0.3,1.0,0.002),(1.0,0.3,1.0,0.002),(1.0,0.3,1.0,0.002),(0.6,0.15,1.0,0.008),(0.6,0.15,1.0,0.004),(1.4,0.5,1.0,0.002),(0.6,0.15,1.0,0.002), (1.2,0.4,1.0,0.004),(1.5,0.5,1.0,0.014),(1.5,0.5,1.0,0.003),(1.8,0.6,1.0,0.006),(1.2,0.4,1.0,0.003),(1.4,0.5,1.0,0.002),(2.2,0.8,1.0,0.002),(2.5,0.9,1.0,0.005),(2.2,0.8,1.0,0.005),(2.5,0.9,1.0,0.002),
                    (1.2,0.4,1.0,0.004),(1.5,0.5,1.0,0.022),(1.2,0.4,1.0,0.002),(1.4,0.5,1.0,0.005),(1.2,0.4,1.0,0.003),(1.0,0.3,1.0,0.002),(1.0,0.3,1.0,0.002),(1.0,0.3,1.0,0.002),(1.0,0.3,1.0,0.002),(0.6,0.15,1.0,0.003), (0.6,0.15,1.0,0.002),(1.5,0.5,1.0,0.003),(1.8,0.6,1.0,0.002),(1.2,0.4,1.0,0.002),(2.5,0.9,1.0,0.003),(2.2,0.8,1.0,0.002),(1.5,0.5,1.0,0.003),(1.2,0.4,1.0,0.002),(1.4,0.5,1.0,0.002),(1.2,0.4,1.0,0.002))},
        },

        "Maintenance": {
            # Sorted: Wagons [Alphabetical by Design] [BCACBM, BCN, BLC, BOXN, BOXNHL, BRN, BTPN, BVM, EMU, ICF, LHB, VB16] | Elements: [SchA, SchB, IOH, POH: Weeks | SchAMD, SchBMD, IOHMD, POHMD: KM | FOR]
            "Wagons": ((4, 13, 36, 96, 25000, 50000, 100000, 140000, 0.009), (4, 13, 36, 96, 25000, 50000, 100000, 140000, 0.009), (4,13,36,96,25000,50000,100000,127500,0.010),(4,13,36,96,25000,50000,100000,142500,0.013),(4,13,36,96,25000,50000,100000,142500,0.012),(4,13,36,96,25000,50000,100000,112500,0.010),
                (4, 13, 36, 96, 25000, 50000, 100000, 120000, 0.009), (4, 13, 36, 78, 25000, 50000, 80000, 102000, 0.015), (4,13,36,156,25000,50000,80000,360000,0.018),(4,13,78,234,25000,50000,80000,360000,0.008),(4,13,78,234,30000,60000,100000,415000,0.006),(12,24,52,156,40000,80000,600000,395000,0.016)),
            # Sorted: Segments [Alphabetical by Group] [A, B, C, D, D-Spl, E] | Elements: [Segment Capacity]
            "Segments": (520, 650, 780, 1040, 910, 1300)
        },

        # Environment [Alphabetical by Zone]: CR, ECR, ECoR, ER, KR, NCR, NER, NFR, NR, NWR, SCR, SCoR, SECR, SER, SR, SWR, WCR, WR | Elements: [Rain (mm/wk), Temperature (°C)]
        "Environment": (
            ((0.0, 48.0), (12.0, 40.0)), ((0.0, 38.0), (8.0, 42.0)), ((0.0, 58.0), (14.0, 40.0)), ((0.0, 62.0), (10.0, 40.0)), ((0.0, 115.0), (18.0, 36.0)), ((0.0, 32.0), (5.0, 45.0)),
            ((0.0, 68.0), (8.0, 36.0)), ((0.0, 96.0), (5.0, 34.0)), ((0.0, 28.0), (2.0, 45.0)), ((0.0, 14.0), (5.0, 48.0)), ((0.0, 34.0), (12.0, 44.0)), ((0.0, 38.0), (16.0, 42.0)),
            ((0.0, 46.0), (10.0, 44.0)), ((0.0, 54.0), (10.0, 42.0)), ((0.0, 46.0), (18.0, 40.0)), ((0.0, 54.0), (15.0, 38.0)), ((0.0, 30.0), (6.0, 46.0)), ((0.0, 24.0), (8.0, 44.0))
        ),

        # Seasonality [Alphabetical by Zone]: CR, ECR, ECoR, ER, KR, NCR, NER, NFR, NR, NWR, SCR, SCoR, SECR, SER, SR, SWR, WCR, WR
        "Seasonality": (
            (1.00, 0.18, -4.20, 0.09, -1.80), (1.00, 0.10, -2.66, 0.05, -0.80), (1.00, 0.14, -3.60, 0.07, -1.80), (1.00, 0.12, -1.20, 0.06, -0.60), (1.00, 0.24, -5.50, 0.12, -2.80), (1.00, 0.08, -1.00, 0.04, -0.50),
            (1.00, 0.20, -2.66, 0.10, -1.20), (1.00, 0.28, -3.60, 0.14, -1.80), (1.00, 0.15, -4.50, 0.08, -2.20), (1.00, 0.12, -0.60, 0.06, -0.30), (1.00, 0.09, -2.66, 0.04, -1.20), (1.00, 0.28, -5.07, 0.14, -2.66),
            (1.00, 0.08, -1.80, 0.04, -0.90), (1.00, 0.16, -4.20, 0.10, -2.10), (1.00, 0.14, -3.60, 0.10, -4.20), (1.00, 0.35, -5.07, 0.18, -2.66), (1.00, 0.08, -3.60, 0.04, -1.80), (1.00, 0.22, -4.20, 0.11, -2.10)
        ),
    },

    "Analytics": {
        "Backends": {("onnx", "tensorrt"): "TensorRTExecutionProvider", ("torch", "cuda"): "CUDAExecutionProvider", ("onnx", "cuda"): "CUDAExecutionProvider", ("torch", "hip"): "MIGraphXExecutionProvider", ("onnx", "rocm"): "MIGraphXExecutionProvider", ("qnn", "npu"): "QnnExecutionProvider", ("torch", "mps"): "MpsExecutionProvider", ("onnx", "coreml"): "CoreMLExecutionProvider", ("openvino", "cpu"): "OpenVINOExecutionProvider", ("openvino", "gpu"): "OpenVINOExecutionProvider", ("openvino", "npu"): "OpenVINOExecutionProvider", ("onnx", "cpu"): "CPUExecutionProvider", ("cpu", "cpu"): "CPUExecutionProvider"}, "Split": 0.7,
        "Targets": ("Attrition", "Detention", "Saturation", "Utilization"), "Paths": {"Database": "./.Database/Database"}, "Lookback": 13, "Horizon": 4, "Chunk": 12, "SessionChunk": 4096
    },


    "Adjudicator": {
        "Actions": ("ScheduledWithdrawal", "ImmediateWithdrawal", "LocoLink", "SpeedRestriction", "TrafficRegulation", "RouteDiversion", "CrossingPriority", "RakeAugmentation", "ReliefStaging", "RecoveryAllowance", "CrewStaging"),
        "Drivers": ("Attrition", "Detention", "Saturation", "Utilization", "CodalLife", "Track/Duty"),
    },

    "Dashboard": {
        "Thresholds": ((0.62, 0.48), (0.68, 0.52), (0.72, 0.58), (0.28, 0.18), (0.90, 0.80)),
        "Zones": {
            "CR": "Central Railway", "ECR": "East Central Railway", "ECoR": "East Coast Railway", "ER": "Eastern Railway", "KR": "Konkan Railway", "NCR": "North Central Railway",
            "NER": "North Eastern Railway", "NFR": "Northeast Frontier Railway", "NR": "Northern Railway", "NWR": "North Western Railway", "SCR": "South Central Railway", "SCoR": "South Coast Railway",
            "SECR": "South East Central Railway", "SER": "South Eastern Railway", "SR": "Southern Railway", "SWR": "South Western Railway", "WCR": "West Central Railway", "WR": "Western Railway"
        },
        "Divisions": {
            "AGC": "Agra", "ADI": "Ahmedabad", "ADRA": "Adra", "AII": "Ajmer", "ALP": "Alipurduar", "AMB": "Ambala", "ASN": "Asansol", "BKN": "Bikaner", "BPL": "Bhopal", "BSB": "Varanasi", "BSL": "Bhusawal", "BSP": "Bilaspur", "BVP": "Bhavnagar", "BRC": "Vadodara", "BZA": "Vijayawada", "CKP": "Chakradharpur", "CSMT": "Mumbai CSMT", "DLI": "Delhi", "DNR": "Danapur", "DDU": "Pt. Deen Dayal Upadhyaya",
            "DHN": "Dhanbad", "FZR": "Firozpur", "GNT": "Guntur", "GTL": "Guntakal", "HWH": "Howrah", "HYB": "Hyderabad", "IZZ": "Izzatnagar", "JAT": "Jammu Tawi", "JBP": "Jabalpur", "JHS": "Jhansi", "JP": "Jaipur", "JU": "Jodhpur", "KIR": "Katihar", "KOTA": "Kota", "KUR": "Khurda Road", "KTA": "Kota", "KAWR": "Karwar", "KGP": "Kharagpur", "LKO": "Lucknow", "LJN": "Lucknow NER", "LDM": "Lumding", "MAS": "Chennai",
            "MDU": "Madurai", "MLDT": "Malda", "MB": "Moradabad", "MMCT": "Mumbai Central", "MYS": "Mysuru", "BLR": "Bengaluru", "NGP": "Nagpur", "NED": "Nanded", "PRYJ": "Prayagraj", "PAL": "Palakkad", "PUNE": "Pune", "R": "Raipur", "RN": "Ratnagiri", "RTM": "Ratlam", "RGDA": "Rayagada", "RJT": "Rajkot", "RNC": "Ranchi", "RNY": "Rangiya", "SA": "Salem", "SBP": "Sambalpur",
            "SC": "Secunderabad", "SDAH": "Sealdah", "SPJ": "Samastipur", "SEE": "Sonpur", "SBC": "Bengaluru City", "SUR": "Solapur", "TPJ": "Tiruchchirappalli", "TSK": "Tinsukia", "TVC": "Thiruvananthapuram", "UBL": "Hubballi", "UMB": "Ambala", "VGLJ": "VGL Jhansi Junction", "VSKP": "Visakhapatnam"
        },

        "HTML": """<!DOCTYPE html><html lang="en"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1.0"><title>Agradrishti — Predictive Operations Intelligence</title><script src="https://cdn.tailwindcss.com"></script><link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin><link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap" rel="stylesheet"><style>{{ CSS | safe }}</style></head><body class="min-h-screen"><div class="max-w-[1320px] mx-auto px-4 sm:px-6 lg:px-8 py-6 sm:py-8 space-y-7">
            <header class="pb-5 border-b border-[#232730]">
                <div class="flex flex-col lg:flex-row lg:items-end lg:justify-between gap-4">
                    <div>
                        <h1 class="text-2xl sm:text-[26px] font-semibold tracking-tight text-[#F3F4F6]">Agradrishti — Predictive Operations Intelligence</h1>
                        <p id="hSub" class="mt-1.5 text-sm text-[#9CA3AF]">4-Week Temporal CNN Forecast &amp; Traceable Operational Adjudication across Indian Railways</p>
                    </div>
                    <div class="flex flex-wrap items-center gap-2.5 self-start lg:self-end">
                        <span id="hPill" class="inline-flex items-center px-3 py-1.5 rounded-[6px] bg-[#13161C] border border-[#232730] text-xs mono text-[#E7E2D8]">— Decisions · 10 Classes</span>
                        <button type="button" id="XBTN" class="inline-flex items-center px-3.5 py-1.5 rounded-[6px] bg-[#E7E2D8] text-[#090A0D] text-xs font-semibold hover:opacity-90 transition cursor-pointer">↓ Export JSON</button>
                    </div>
                </div>
            </header>

            <div id="SkeletonScreen" class="space-y-6">
                <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">{% for _ in range(MC) %}<div class="Skeleton h-24 rounded-[6px]"></div>{% endfor %}</div>
                <div class="grid grid-cols-1 lg:grid-cols-12 gap-6"><div class="lg:col-span-7 Skeleton h-64 rounded-[6px]"></div><div class="lg:col-span-5 Skeleton h-64 rounded-[6px]"></div></div>
                <div class="Skeleton h-52 rounded-[6px]"></div>
                <div class="grid grid-cols-1 lg:grid-cols-12 gap-6"><div class="lg:col-span-7 Skeleton h-96 rounded-[6px]"></div><div class="lg:col-span-5 Skeleton h-96 rounded-[6px]"></div></div>
            </div>

            <main id="AppMain" style="display:none" class="space-y-7">
                <section id="kpis" class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4"></section>

                <section class="grid grid-cols-1 lg:grid-cols-12 gap-6 items-stretch">
                    <div class="lg:col-span-7 card overflow-hidden flex flex-col">
                        <div class="px-5 py-4 border-b border-[#232730] flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
                            <div><h2 class="text-base font-semibold text-[#F3F4F6]">Target Confidence Matrix</h2><p class="text-xs text-[#9CA3AF] mt-0.5">Select Overall or any forecast target to inspect skill against threshold bands</p></div>
                            <span class="text-xs mono text-[#6B7280]">Out-of-Sample Evaluation</span>
                        </div>
                        <div class="overflow-x-auto flex-1">
                            <table class="w-full text-left border-collapse">
                                <thead><tr class="border-b border-[#232730] text-[11px] font-medium uppercase tracking-wider text-[#6B7280]"><th class="py-3 pl-4 pr-3">Stratum / Target</th><th class="py-3 px-2.5 text-right">Concordance</th><th class="py-3 px-2.5 text-right">Sensitivity</th><th class="py-3 px-2.5 text-right">Discrimination</th><th class="py-3 px-2.5 text-right">MASE</th><th class="py-3 pl-2.5 pr-4 text-right">Wasserstein</th></tr></thead>
                                <tbody id="mBody" class="divide-y divide-[#232730] text-xs"></tbody>
                            </table>
                        </div>
                    </div>

                    <div class="lg:col-span-5 card p-5 flex flex-col justify-between">
                        <div>
                            <div class="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 pb-4 border-b border-[#232730]">
                                <div><h3 id="cTitle" class="text-sm font-semibold text-[#F3F4F6]">—</h3><p id="cSub" class="text-xs text-[#9CA3AF] mt-0.5">—</p></div>
                                <div class="inline-flex items-center gap-1.5 self-start sm:self-center">
                                    <button type="button" class="pill-btn md active" data-v="sel">Selected Row</button>
                                    <button type="button" class="pill-btn md" data-v="all">All 4 Targets</button>
                                </div>
                            </div>
                            <div class="flex flex-wrap items-center gap-4 mt-4 mb-4 text-xs text-[#9CA3AF]">
                                <span class="inline-flex items-center gap-1.5"><span class="w-2.5 h-2.5 rounded-sm bg-[#10B981]"></span> Excellent</span>
                                <span class="inline-flex items-center gap-1.5"><span class="w-2.5 h-2.5 rounded-sm bg-[#F59E0B]"></span> Marginal</span>
                                <span class="inline-flex items-center gap-1.5"><span class="w-2.5 h-2.5 rounded-sm bg-[#EF4444]"></span> Degraded</span>
                            </div>
                            <div id="chart" class="py-1"></div>
                        </div>
                        <div class="mt-5 pt-4 border-t border-[#232730]"><p class="text-xs leading-relaxed text-[#9CA3AF]"><span class="font-medium text-[#E7E2D8]">Key Finding:</span> <span id="finding"></span></p></div>
                    </div>
                </section>

                <section class="card p-5 sm:p-6">
                    <div class="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4 pb-5 border-b border-[#232730]">
                        <div><h2 class="text-base font-semibold text-[#F3F4F6]">Adjudication Distribution &amp; Causal Attribution</h2><p class="text-xs text-[#9CA3AF] mt-0.5">Decision volume and breach breakdown across rule classes, primary drivers, and &sigma;-threshold bands (click any bar to filter manifest)</p></div>
                        <div class="flex flex-wrap items-center gap-2">
                            <button type="button" class="pill-btn dist-btn active" data-d="class">By Decision Class</button>
                            <button type="button" class="pill-btn dist-btn" data-d="driver">By Primary Driver</button>
                            <button type="button" class="pill-btn dist-btn" data-d="band">By Threshold Band</button>
                        </div>
                    </div>
                    <div class="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 my-4 text-xs">
                        <div class="flex flex-wrap items-center gap-5 text-[#9CA3AF]">
                            <span class="inline-flex items-center gap-2"><span class="w-3 h-3 rounded-sm bg-[#F59E0B]"></span>Asset (A1–A3)</span>
                            <span class="inline-flex items-center gap-2"><span class="w-3 h-3 rounded-sm bg-[#3B82F6]"></span>Network (N1–N3)</span>
                            <span class="inline-flex items-center gap-2"><span class="w-3 h-3 rounded-sm bg-[#10B981]"></span>Schedule (S1–S4)</span>
                        </div>
                        <div id="distSummary" class="mono text-xs text-[#E7E2D8]"></div>
                    </div>
                    <div id="distBars" class="space-y-3 mt-4"></div>
                </section>

                <section class="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
                    <div class="lg:col-span-7 card overflow-hidden">
                        <div class="p-5 border-b border-[#232730] space-y-3">
                            <div class="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
                                <div><h2 class="text-base font-semibold text-[#F3F4F6]">Adjudication Decision Manifest</h2><p id="tCount" class="text-xs text-[#9CA3AF] mt-0.5"></p></div>
                                <div class="flex flex-wrap items-center gap-2">
                                    <div class="inline-flex items-center gap-1 pr-2 border-r border-[#232730]" id="grpTabs">
                                        <button type="button" class="pill-btn grp-btn active" data-g="All">All</button>
                                        <button type="button" class="pill-btn grp-btn" data-g="A">Asset</button>
                                        <button type="button" class="pill-btn grp-btn" data-g="N">Network</button>
                                        <button type="button" class="pill-btn grp-btn" data-g="S">Schedule</button>
                                    </div>
                                    <div class="inline-flex items-center gap-1" id="bndTabs">
                                        <button type="button" class="pill-btn bnd-btn active" data-b="ALL">All Bands</button>
                                        <button type="button" class="pill-btn bnd-btn" data-b="2">Danger (2.1&sigma;)</button>
                                        <button type="button" class="pill-btn bnd-btn" data-b="1">Alert (1.4&sigma;)</button>
                                        <button type="button" class="pill-btn bnd-btn" data-b="0">Standard (1.0&sigma;)</button>
                                    </div>
                                </div>
                            </div>
                            <div class="flex flex-col sm:flex-row items-stretch sm:items-center gap-2">
                                <input type="search" id="MSearch" class="flex-1 bg-[#090A0D] border border-[#232730] focus:border-[#E7E2D8] rounded-[4px] px-3 py-1.5 text-xs text-[#F3F4F6] placeholder-[#6B7280] outline-none" placeholder="Search Decision ID, Loco/Wagon/Train No., Station, Zone, Division, or Action…">
                                <button type="button" id="ResetBtn" class="pill-btn hidden">Reset Filters</button>
                            </div>
                        </div>
                        <div class="overflow-x-auto">
                            <table class="w-full text-left border-collapse">
                                <thead><tr class="border-b border-[#232730] text-[11px] font-medium uppercase tracking-wider text-[#6B7280]"><th class="py-3 pl-4 pr-3">Decision &amp; Entity</th><th class="py-3 px-2.5">Zone</th><th class="py-3 px-2.5">Driver</th><th class="py-3 px-2.5">Recommendation</th><th class="py-3 px-2.5 text-right">Severity</th><th class="py-3 pl-2.5 pr-4 text-right">Band</th></tr></thead>
                                <tbody id="MB" class="divide-y divide-[#232730] text-xs"></tbody>
                            </table>
                        </div>
                        <div class="px-4 py-3 border-t border-[#232730] flex flex-wrap items-center justify-between gap-2 text-xs text-[#9CA3AF]" id="MPG">
                            <span>Showing <b id="MST" class="text-[#F3F4F6] mono">0</b>–<b id="MED" class="text-[#F3F4F6] mono">0</b> of <b id="MTotal" class="text-[#F3F4F6] mono">0</b></span>
                            <div class="flex items-center gap-1.5">
                                <button type="button" class="pill-btn" id="MPV" disabled>← Prev</button>
                                <div class="flex items-center gap-1" id="MNums"></div>
                                <button type="button" class="pill-btn" id="MNext">Next →</button>
                            </div>
                        </div>
                    </div>

                    <div class="lg:col-span-5 card p-5 lg:sticky lg:top-6" id="DP">
                        <p class="py-12 text-center text-xs text-[#6B7280]">Select a decision row to inspect its operational trace</p>
                    </div>
                </section>

                <footer class="text-[11px] text-[#6B7280] leading-relaxed">Agradrishti Batch Decision-Support Pipeline · Thresholds S / A / D calibrated at training mean + 1.0&sigma; / 1.4&sigma; / 2.1&sigma; · Quantized manifest sorted by normalized breach severity.</footer>
            </main>
        </div><script>{{ JS | safe }}</script></body></html>""",

        "CSS": """:root{--bg-canvas:#090A0D;--bg-surface:#13161C;--bg-surface-hover:#191D26;--border-hairline:#232730;--accent-stone:#E7E2D8;--accent-stone-ink:#090A0D;--text-primary:#F3F4F6;--text-secondary:#9CA3AF}
        *{box-sizing:border-box}
        body{background-color:var(--bg-canvas);color:var(--text-primary);font-family:'Inter',-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;-webkit-font-smoothing:antialiased;margin:0}
        .mono{font-family:'JetBrains Mono',ui-monospace,SFMono-Regular,monospace;font-variant-numeric:tabular-nums}
        .card{background-color:var(--bg-surface);border:1px solid var(--border-hairline);border-radius:6px}
        .pill-btn{font-size:.75rem;font-weight:500;padding:.375rem .75rem;border-radius:4px;border:1px solid var(--border-hairline);background-color:transparent;color:var(--text-secondary);cursor:pointer;transition:background-color .15s ease,color .15s ease,border-color .15s ease}
        .pill-btn:hover:not(:disabled){color:var(--text-primary);border-color:#343A46}
        .pill-btn.active{background-color:var(--accent-stone);color:var(--accent-stone-ink);border-color:var(--accent-stone);font-weight:600}
        .pill-btn:disabled{opacity:.35;cursor:not-allowed}
        .matrix-row,.triage-row{border-left:3px solid transparent;cursor:pointer;transition:background-color .12s ease,border-color .12s ease}
        .matrix-row:hover,.triage-row:hover{background-color:var(--bg-surface-hover)}
        .matrix-row.selected,.triage-row.selected{background-color:#171B24;border-left-color:var(--accent-stone)}
        .bar-smooth{transition:width .28s cubic-bezier(.22,1,.36,1)}
        @keyframes Shimmer{to{background-position:200% 0}}
        .Skeleton{background:linear-gradient(90deg,#13161C 25%,#191D26 50%,#13161C 75%) 0 0/200% 100%;animation:Shimmer 1.5s infinite;border:1px solid #232730}
        ::-webkit-scrollbar{width:5px;height:5px}::-webkit-scrollbar-track{background:#090A0D}::-webkit-scrollbar-thumb{background:#232730;border-radius:3px}""",

        "JS": """const MNF={{ MANIFEST | safe }}, EVL={{ EVALUATIONS | safe }}, THS={{ THRESHOLDS | safe }}, ZNS={{ ZONES | safe }}, DVS={{ DIVISIONS | safe }};
        const MTR=['Concordance','Sensitivity','Discrimination','MASE','Wasserstein'];
        const BND_LBL=['Excellent','Marginal','Degraded'], BND_CLR=['#10B981','#F59E0B','#EF4444'];
        const SEV_BND={2:{lbl:'Danger (2.1σ)',short:'Danger',cls:'bg-[#EF4444]/15 text-[#EF4444] border-[#EF4444]/30',txt:'text-[#EF4444]'},1:{lbl:'Alert (1.4σ)',short:'Alert',cls:'bg-[#F59E0B]/15 text-[#F59E0B] border-[#F59E0B]/30',txt:'text-[#F59E0B]'},0:{lbl:'Standard (1.0σ)',short:'Standard',cls:'bg-[#E7E2D8]/10 text-[#E7E2D8] border-[#E7E2D8]/25',txt:'text-[#F3F4F6]'}};
        const CLS_META={
            A1:{name:'Scheduled / Immediate Withdrawal',grp:'A',std:'RDSO Codal Life & Repeat-Failure Standard'},
            A2:{name:'Loco Link Reassignment',grp:'A',std:'RDSO Zero-Defect Priority Coaching Traction'},
            A3:{name:'ART / ARME Relief Staging',grp:'A',std:'Critical Failure Readiness Standard'},
            N1:{name:'Speed Restriction Caution Order',grp:'N',std:'IRPWM Track Fatigue & Capacity Order'},
            N2:{name:'Traffic Regulation Freight Hold',grp:'N',std:'IR Block Working Coaching Punctuality'},
            N3:{name:'Corridor Route Diversion',grp:'N',std:'IRPWM USFD IMR Critical Rail Defect'},
            S1:{name:'Crossing Loop Precedence',grp:'S',std:'IR GR 4.02 Precedence at Loop Stations'},
            S2:{name:'Rake Composition Augmentation',grp:'S',std:'IR Coaching (24-Coach/EPL) & Freight (58-Wagon)'},
            S3:{name:'Working Time Table Recovery Slack',grp:'S',std:'IR WTT Engineering & Traffic Allowance'},
            S4:{name:'Crew Relief Staging Notice',grp:'S',std:'IR HOER 9-Hr Duty / 10-Hr Running Limit'}
        };
        const $ = I => document.getElementById(I);
        const PCT = V => (Number(V) * 100).toFixed(1) + '%';
        const BARW = V => Math.max(2, Math.min(100, Number(V) * 100)).toFixed(1);
        const BAND = (V, [E, M]) => Number(V) >= E ? 0 : Number(V) >= M ? 1 : 2;
        const Tog = (C, El, Fn) => { document.querySelectorAll('.' + C).forEach(B => B.classList.toggle('active', B === El)); Fn(); };

        $('kpis').innerHTML = MTR.map((K, I) => {
            const V = Number(EVL.General[K]), [E, M] = THS[I], B = BAND(V, [E, M]), C = BND_CLR[B];
            return `<div class="card p-5">
                <div class="flex items-center justify-between"><span class="text-xs font-medium text-[#9CA3AF]">${K}</span><span class="w-2.5 h-2.5 rounded-full" style="background:${C}"></span></div>
                <div class="mt-2.5 flex items-baseline gap-2.5"><span class="text-2xl sm:text-[28px] font-semibold mono text-[#F3F4F6]">${PCT(V)}</span><span class="text-xs mono" style="color:${C}">${BND_LBL[B]}</span></div>
                <p class="mt-2 text-xs text-[#9CA3AF]">Target &ge; ${PCT(E)} <span class="text-[#6B7280] mono">(Min ${PCT(M)})</span></p>
            </div>`;
        }).join('');

        const MATRIX = [
            { lbl: 'Overall Aggregate', sub: 'Network-Wide Mean', vals: EVL.General, isTarget: false },
            ...Object.entries(EVL.Targets || {}).map(([N, V]) => ({ lbl: N, sub: '4-Week Horizon Target', vals: V, isTarget: true }))
        ];
        const S = { M: 0, V: 'sel', D: 'class', G: 'All', B: 'ALL', C: 'ALL', DRV: 'ALL', Q: '', PAG: 1, PSZ: 20, I: 0 };

        const RenderMatrix = () => {
            $('mBody').innerHTML = MATRIX.map((R, I) => {
                const X = I === S.M;
                const TDs = MTR.map((K, J) => {
                    const V = Number(R.vals[K]), B = BAND(V, THS[J]), C = BND_CLR[B];
                    return `<td class="py-3 px-2.5 text-right mono font-medium" style="color:${B === 0 ? '#F3F4F6' : C}">${PCT(V)}</td>`;
                }).join('');
                return `<tr class="matrix-row ${X ? 'selected' : ''}" data-mi="${I}">
                    <td class="py-3 pl-4 pr-3 font-medium ${X ? 'text-[#E7E2D8]' : 'text-[#F3F4F6]'}">${R.isTarget ? '<span class="text-[#6B7280] mr-1">&bull;</span>' : ''}${R.lbl}<span class="block text-[10px] mono font-normal text-[#6B7280]">${R.sub}</span></td>
                    ${TDs}
                </tr>`;
            }).join('');
        };

        const RenderChart = () => {
            const R = MATRIX[S.M];
            if (S.V === 'sel') {
                $('cTitle').textContent = R.lbl;
                $('cSub').textContent = `${R.sub} · Threshold ticks show Marginal & Excellent cutoffs`;
                $('chart').innerHTML = `<div class="space-y-3.5">${MTR.map((K, I) => {
                    const V = Number(R.vals[K]), [E, M] = THS[I], B = BAND(V, [E, M]), C = BND_CLR[B];
                    return `<div>
                        <div class="flex items-baseline justify-between text-xs mb-1.5"><span class="font-medium text-[#F3F4F6]">${K}</span><span class="mono"><strong style="color:${C}">${PCT(V)}</strong><span class="text-[#6B7280] ml-1.5">(${BND_LBL[B]})</span></span></div>
                        <div class="relative h-5 bg-[#090A0D] border border-[#232730] rounded-[4px] flex items-center">
                            <div class="bar-smooth h-full rounded-l-[3px] opacity-85" style="width:${BARW(V)}%;background-color:${C}"></div>
                            <div class="absolute top-0 bottom-0 w-[2px] bg-[#9CA3AF]" style="left:${BARW(M)}%" title="Marginal: ${PCT(M)}"></div>
                            <div class="absolute top-0 bottom-0 w-[2px] bg-[#F3F4F6]" style="left:${BARW(E)}%" title="Excellent: ${PCT(E)}"></div>
                        </div>
                    </div>`;
                }).join('')}</div>`;
            } else {
                $('cTitle').textContent = 'All 4 Forecast Targets (Side-by-Side)';
                $('cSub').textContent = 'Concordance / Sensitivity / Discrimination across targets';
                $('chart').innerHTML = `<div class="space-y-3.5">${MATRIX.filter(X => X.isTarget).map(T => {
                    const C0 = Number(T.vals.Concordance), C1 = Number(T.vals.Sensitivity), C2 = Number(T.vals.Discrimination);
                    return `<div>
                        <div class="flex items-center justify-between text-xs mb-1"><span class="font-medium text-[#F3F4F6]">${T.lbl}</span><span class="mono text-[11px] text-[#9CA3AF]"><span class="text-[#3B82F6]">${PCT(C0)}</span> / <span class="text-[#F59E0B]">${PCT(C1)}</span> / <strong class="text-[#10B981]">${PCT(C2)}</strong></span></div>
                        <div class="space-y-1">
                            <div class="h-1.5 bg-[#090A0D] rounded-sm overflow-hidden"><div class="bar-smooth h-full bg-[#3B82F6]" style="width:${BARW(C0)}%"></div></div>
                            <div class="h-1.5 bg-[#090A0D] rounded-sm overflow-hidden"><div class="bar-smooth h-full bg-[#F59E0B]" style="width:${BARW(C1)}%"></div></div>
                            <div class="h-2 bg-[#090A0D] rounded-sm overflow-hidden"><div class="bar-smooth h-full bg-[#10B981]" style="width:${BARW(C2)}%"></div></div>
                        </div>
                    </div>`;
                }).join('')}</div>`;
            }
            const Weak = MTR.map((K, I) => ({ K, V: Number(R.vals[K]), B: BAND(Number(R.vals[K]), THS[I]) })).filter(X => X.B > 0);
            $('finding').textContent = Weak.length
                ? `${R.lbl} shows ${Weak.map(W => `${W.K} at ${PCT(W.V)} (${BND_LBL[W.B]})`).join(', ')}; review downstream ${R.lbl}-driven decisions with operational context.`
                : `${R.lbl} clears all five Excellent threshold gates across the 4-week forecast horizon.`;
        };

        const FMN = Object.entries(MNF).flatMap(([CLS, D]) => D?.ID?.map((ID, I) => ({
            CLS,
            ID,
            UNT: D.Entity?.[I] ?? '—',
            ACT: D.Action?.[I] ?? '—',
            TRG: D.Target?.[I] ?? '—',
            Zone: D.Zone?.[I] ?? '—',
            Division: D.Division?.[I] ?? '—',
            Details: D.Details?.[I] ?? '—',
            Severity: Number(D.Severity?.[I] ?? 1.0),
            Band: Number(D.Band?.[I] ?? 0),
            Driver: D.Driver?.[I] ?? '—',
            Impact: Number(D.Impact?.[I] ?? 0)
        })) ?? []).sort((A, B) => B.Severity - A.Severity || B.Impact - A.Impact);

        $('hPill').textContent = `${FMN.length.toLocaleString()} Decisions · ${Object.keys(MNF).length} Active Classes`;

        const RenderDist = () => {
            const Cnt = G => FMN.filter(R => R.CLS[0] === G).length;
            const TOT = FMN.length || 1;
            $('distSummary').textContent = `Asset: ${Cnt('A').toLocaleString()} (${(Cnt('A') / TOT * 100).toFixed(1)}%) · Network: ${Cnt('N').toLocaleString()} (${(Cnt('N') / TOT * 100).toFixed(1)}%) · Schedule: ${Cnt('S').toLocaleString()} (${(Cnt('S') / TOT * 100).toFixed(1)}%)`;

            let Items = [];
            if (S.D === 'class') {
                Items = Object.entries(CLS_META).map(([K, M]) => ({
                    key: K, type: 'C', label: `${K} — ${M.name}`, tag: M.grp === 'A' ? 'Asset' : M.grp === 'N' ? 'Network' : 'Schedule',
                    clr: M.grp === 'A' ? '#F59E0B' : M.grp === 'N' ? '#3B82F6' : '#10B981',
                    tgCls: M.grp === 'A' ? 'text-[#F59E0B] bg-[#F59E0B]/10 border-[#F59E0B]/25' : M.grp === 'N' ? 'text-[#3B82F6] bg-[#3B82F6]/10 border-[#3B82F6]/25' : 'text-[#10B981] bg-[#10B981]/10 border-[#10B981]/25',
                    val: FMN.filter(R => R.CLS === K).length,
                    active: S.C === K
                }));
            } else if (S.D === 'driver') {
                const DRVS = [...new Set(FMN.map(R => R.Driver))];
                Items = DRVS.map(D => ({
                    key: D, type: 'DRV', label: D, tag: ['Attrition', 'Detention', 'Saturation', 'Utilization'].includes(D) ? 'ML Target' : 'Rule Standard',
                    clr: ['Attrition', 'Detention', 'Saturation', 'Utilization'].includes(D) ? '#3B82F6' : '#E7E2D8',
                    tgCls: ['Attrition', 'Detention', 'Saturation', 'Utilization'].includes(D) ? 'text-[#3B82F6] bg-[#3B82F6]/10 border-[#3B82F6]/25' : 'text-[#E7E2D8] bg-[#E7E2D8]/10 border-[#E7E2D8]/25',
                    val: FMN.filter(R => R.Driver === D).length,
                    active: S.DRV === D
                })).sort((A, B) => B.val - A.val);
            } else {
                Items = [2, 1, 0].map(B => ({
                    key: String(B), type: 'B', label: SEV_BND[B].lbl, tag: B === 2 ? 'Critical' : B === 1 ? 'Elevated' : 'Advisory',
                    clr: B === 2 ? '#EF4444' : B === 1 ? '#F59E0B' : '#E7E2D8',
                    tgCls: SEV_BND[B].cls,
                    val: FMN.filter(R => R.Band === B).length,
                    active: S.B === String(B)
                }));
            }

            const MAX = Math.max(1, ...Items.map(X => X.val));
            $('distBars').innerHTML = Items.map(X => `
                <div class="grid grid-cols-12 items-center gap-3 cursor-pointer group" data-dtype="${X.type}" data-dkey="${X.key}">
                    <div class="col-span-5 sm:col-span-4 flex items-center justify-between gap-2">
                        <span class="mono text-xs ${X.active ? 'text-[#E7E2D8] font-semibold' : 'text-[#F3F4F6] group-hover:text-[#E7E2D8]'} truncate">${X.label}</span>
                        <span class="hidden sm:inline-block px-2 py-0.5 text-[10px] font-medium rounded border ${X.tgCls}">${X.tag}</span>
                    </div>
                    <div class="col-span-5 sm:col-span-7 h-3 bg-[#090A0D] border ${X.active ? 'border-[#E7E2D8]' : 'border-[#232730]'} rounded-[3px] overflow-hidden">
                        <div class="bar-smooth h-full" style="width:${(X.val / MAX * 100).toFixed(1)}%;background-color:${X.clr}"></div>
                    </div>
                    <div class="col-span-2 sm:col-span-1 text-right mono text-xs font-medium text-[#F3F4F6]">${X.val.toLocaleString()}</div>
                </div>`).join('');
        };

        const PBTS = (P, M) => {
            if (M <= 7) return Array.from({ length: M }, (_, I) => `<button type="button" class="pill-btn !px-2.5 !py-1 mono ${P === I + 1 ? 'active' : ''}" data-p="${I + 1}">${I + 1}</button>`).join('');
            let ST = Math.max(2, P - 1), EN = Math.min(M - 1, P + 1);
            if (P <= 3) { ST = 2; EN = 4; } else if (P >= M - 2) { ST = M - 3; EN = M - 1; }
            return `<button type="button" class="pill-btn !px-2.5 !py-1 mono ${P === 1 ? 'active' : ''}" data-p="1">1</button>` + (ST > 2 ? '<span class="px-1 text-[#6B7280]">…</span>' : '') + Array.from({ length: EN - ST + 1 }, (_, I) => `<button type="button" class="pill-btn !px-2.5 !py-1 mono ${P === ST + I ? 'active' : ''}" data-p="${ST + I}">${ST + I}</button>`).join('') + (EN < M - 1 ? '<span class="px-1 text-[#6B7280]">…</span>' : '') + `<button type="button" class="pill-btn !px-2.5 !py-1 mono ${P === M ? 'active' : ''}" data-p="${M}">${M}</button>`;
        };

        const RenderInspector = R => {
            if (!R) { $('DP').innerHTML = '<p class="py-12 text-center text-xs text-[#6B7280]">No decision selected</p>'; return; }
            const BM = SEV_BND[R.Band] || SEV_BND[0], CM = CLS_META[R.CLS] || { name: R.CLS, std: 'Adjudication Rule' };
            const ZFull = ZNS[R.Zone] ? `${R.Zone} (${ZNS[R.Zone]})` : R.Zone;
            const DFull = DVS[R.Division] ? `${R.Division} (${DVS[R.Division]})` : R.Division;
            $('DP').innerHTML = `
                <div class="pb-4 border-b border-[#232730] flex items-start justify-between gap-4">
                    <div class="min-w-0">
                        <span class="text-xs font-medium text-[#9CA3AF]">Per-Decision Trace Inspection</span>
                        <h3 class="text-base font-semibold mono text-[#F3F4F6] mt-1 truncate">${R.UNT}</h3>
                        <p class="text-xs mono text-[#9CA3AF] mt-0.5">${R.ID} · ${ZFull} · ${DFull}</p>
                    </div>
                    <div class="text-right shrink-0">
                        <span class="block text-[11px] text-[#6B7280] uppercase tracking-wider">Severity Ratio</span>
                        <span class="text-2xl font-semibold mono ${BM.txt}">${R.Severity.toFixed(2)}&times;</span>
                    </div>
                </div>
                <div class="mt-4 p-3.5 rounded-[6px] bg-[#090A0D] border border-[#232730] flex items-center justify-between gap-3">
                    <div>
                        <span class="block text-[11px] text-[#6B7280] uppercase tracking-wider">Recommended Intervention</span>
                        <span class="text-sm font-semibold mono text-[#E7E2D8] mt-0.5 block">${R.ACT} &rarr; ${R.TRG}</span>
                    </div>
                    <span class="px-2.5 py-1 rounded text-xs mono font-medium border ${BM.cls}">${BM.short}</span>
                </div>
                <div class="mt-4 grid grid-cols-2 gap-3 text-xs">
                    <div class="p-3 rounded-[6px] bg-[#090A0D] border border-[#232730]"><span class="block text-[10px] uppercase tracking-wider text-[#6B7280]">Threshold Band</span><span class="mono font-medium text-[#F3F4F6] mt-1 block">${BM.lbl}</span></div>
                    <div class="p-3 rounded-[6px] bg-[#090A0D] border border-[#232730]"><span class="block text-[10px] uppercase tracking-wider text-[#6B7280]">Primary Driver</span><span class="mono font-medium text-[#E7E2D8] mt-1 block">${R.Driver}</span></div>
                    <div class="p-3 rounded-[6px] bg-[#090A0D] border border-[#232730]"><span class="block text-[10px] uppercase tracking-wider text-[#6B7280]">Impact Exposure</span><span class="mono font-medium text-[#F3F4F6] mt-1 block">${R.Impact.toLocaleString(undefined, { maximumFractionDigits: 1 })}</span></div>
                    <div class="p-3 rounded-[6px] bg-[#090A0D] border border-[#232730]"><span class="block text-[10px] uppercase tracking-wider text-[#6B7280]">Decision Class</span><span class="mono font-medium text-[#F3F4F6] mt-1 block">${R.CLS} (${CM.grp === 'A' ? 'Asset' : CM.grp === 'N' ? 'Network' : 'Schedule'})</span></div>
                </div>
                <div class="mt-4 pt-4 border-t border-[#232730] space-y-2 text-xs">
                    <div class="flex items-center justify-between"><span class="text-[#9CA3AF]">Governing Standard</span><span class="mono text-[#E7E2D8]">${CM.std}</span></div>
                    <div class="flex items-center justify-between"><span class="text-[#9CA3AF]">Infrastructure Context</span><span class="mono text-[#F3F4F6]">${R.Details}</span></div>
                </div>`;
        };

        const RenderManifest = () => {
            const Q = S.Q.trim().toLowerCase();
            const HasFilter = S.G !== 'All' || S.B !== 'ALL' || S.C !== 'ALL' || S.DRV !== 'ALL' || Q !== '';
            $('ResetBtn').classList.toggle('hidden', !HasFilter);

            const FLT = FMN.filter(R =>
                (S.G === 'All' || R.CLS[0] === S.G) &&
                (S.B === 'ALL' || String(R.Band) === S.B) &&
                (S.C === 'ALL' || R.CLS === S.C) &&
                (S.DRV === 'ALL' || R.Driver === S.DRV) &&
                (!Q || `${R.ID} ${R.UNT} ${R.ACT} ${R.TRG} ${R.Zone} ${ZNS[R.Zone] || ''} ${R.Division} ${DVS[R.Division] || ''} ${R.Details} ${R.Driver}`.toLowerCase().includes(Q))
            );

            const TOT = FLT.length;
            const FilterTag = [S.C !== 'ALL' ? `Class ${S.C}` : '', S.DRV !== 'ALL' ? `Driver: ${S.DRV}` : ''].filter(Boolean).join(' · ');
            $('tCount').textContent = `${TOT.toLocaleString()} matching decisions · sorted by breach severity${FilterTag ? ' · ' + FilterTag : ''}`;

            if (!TOT) {
                $('MB').innerHTML = `<tr><td colspan="6" class="py-8 px-4 text-center text-xs text-[#9CA3AF]">No decisions match the active filters.</td></tr>`;
                $('MPG').style.display = 'none';
                RenderInspector(null);
                return;
            }

            $('MPG').style.display = 'flex';
            const MAX = Math.ceil(TOT / S.PSZ) || 1;
            if (S.PAG > MAX) S.PAG = MAX;
            const IDX = (S.PAG - 1) * S.PSZ, SLC = FLT.slice(IDX, IDX + S.PSZ);
            if (S.I < IDX || S.I >= IDX + SLC.length) S.I = IDX;

            $('MB').innerHTML = SLC.map((R, I) => {
                const GI = IDX + I, X = GI === S.I, BM = SEV_BND[R.Band] || SEV_BND[0];
                return `<tr class="triage-row ${X ? 'selected' : ''}" data-ri="${GI}">
                    <td class="py-3 pl-4 pr-3"><div class="mono font-medium ${X ? 'text-[#E7E2D8]' : 'text-[#F3F4F6]'}">${R.UNT}</div><div class="mono text-[11px] text-[#6B7280] mt-0.5">${R.ID} · ${R.ACT}</div></td>
                    <td class="py-3 px-2.5 mono text-[#9CA3AF]" title="${ZNS[R.Zone] || R.Zone}">${R.Zone}</td>
                    <td class="py-3 px-2.5 text-[#9CA3AF]">${R.Driver}</td>
                    <td class="py-3 px-2.5 mono text-[#F3F4F6]">${R.TRG}</td>
                    <td class="py-3 px-2.5 text-right mono font-semibold ${BM.txt}">${R.Severity.toFixed(2)}&times;</td>
                    <td class="py-3 pl-2.5 pr-4 text-right"><span class="inline-block px-2 py-0.5 rounded text-[11px] font-medium border ${BM.cls}">${BM.short}</span></td>
                </tr>`;
            }).join('');

            $('MNums').innerHTML = PBTS(S.PAG, MAX);
            $('MST').textContent = (IDX + 1).toLocaleString();
            $('MED').textContent = Math.min(IDX + S.PSZ, TOT).toLocaleString();
            $('MTotal').textContent = TOT.toLocaleString();
            $('MPV').disabled = S.PAG === 1;
            $('MNext').disabled = S.PAG === MAX;
            RenderInspector(FLT[S.I]);
        };

        $('mBody').addEventListener('click', E => {
            const R = E.target.closest('tr'); if (!R?.dataset.mi) return;
            S.M = +R.dataset.mi; S.V = 'sel';
            document.querySelectorAll('.md').forEach((B, J) => B.classList.toggle('active', !J));
            RenderMatrix(); RenderChart();
        });
        document.querySelectorAll('.md').forEach(B => B.onclick = () => { S.V = B.dataset.v; Tog('md', B, RenderChart); });
        document.querySelectorAll('.dist-btn').forEach(B => B.onclick = () => { S.D = B.dataset.d; Tog('dist-btn', B, RenderDist); });

        $('distBars').addEventListener('click', E => {
            const Row = E.target.closest('[data-dtype]'); if (!Row) return;
            const { dtype, dkey } = Row.dataset;
            if (dtype === 'C') S.C = S.C === dkey ? 'ALL' : dkey;
            if (dtype === 'DRV') S.DRV = S.DRV === dkey ? 'ALL' : dkey;
            if (dtype === 'B') {
                S.B = S.B === dkey ? 'ALL' : dkey;
                document.querySelectorAll('.bnd-btn').forEach(B => B.classList.toggle('active', B.dataset.b === S.B));
            }
            S.PAG = 1; S.I = 0; RenderDist(); RenderManifest();
        });

        $('grpTabs').addEventListener('click', E => {
            if (!E.target.classList.contains('grp-btn')) return;
            S.G = E.target.dataset.g; S.C = 'ALL'; S.PAG = 1; S.I = 0;
            Tog('grp-btn', E.target, () => { RenderDist(); RenderManifest(); });
        });
        $('bndTabs').addEventListener('click', E => {
            if (!E.target.classList.contains('bnd-btn')) return;
            S.B = E.target.dataset.b; S.PAG = 1; S.I = 0;
            Tog('bnd-btn', E.target, () => { RenderDist(); RenderManifest(); });
        });
        $('MSearch').addEventListener('input', E => { S.Q = E.target.value; S.PAG = 1; S.I = 0; RenderManifest(); });
        $('ResetBtn').onclick = () => {
            S.G = 'All'; S.B = 'ALL'; S.C = 'ALL'; S.DRV = 'ALL'; S.Q = ''; S.PAG = 1; S.I = 0;
            $('MSearch').value = '';
            document.querySelectorAll('.grp-btn').forEach(B => B.classList.toggle('active', B.dataset.g === 'All'));
            document.querySelectorAll('.bnd-btn').forEach(B => B.classList.toggle('active', B.dataset.b === 'ALL'));
            RenderDist(); RenderManifest();
        };

        $('MB').addEventListener('click', E => {
            const R = E.target.closest('tr'); if (!R?.dataset.ri) return;
            S.I = +R.dataset.ri; RenderManifest();
        });
        $('MPV').onclick = () => { if (S.PAG > 1) { S.PAG--; RenderManifest(); } };
        $('MNext').onclick = () => { S.PAG++; RenderManifest(); };
        $('MPG').addEventListener('click', E => { if (E.target.dataset.p) { S.PAG = +E.target.dataset.p; RenderManifest(); } });

        document.addEventListener('keydown', E => {
            if (document.activeElement === $('MSearch') || !['ArrowDown', 'ArrowUp'].includes(E.key)) return;
            E.preventDefault();
            const Rows = [...document.querySelectorAll('#MB tr[data-ri]')];
            const Cur = Rows.findIndex(R => +R.dataset.ri === S.I);
            const Next = E.key === 'ArrowDown' ? Math.min(Rows.length - 1, Cur + 1) : Math.max(0, Cur - 1);
            if (Rows[Next]) { S.I = +Rows[Next].dataset.ri; RenderManifest(); }
        });

        $('XBTN').onclick = async () => {
            const DAT = JSON.stringify({ Manifest: MNF, Evaluations: EVL }, null, 2), NAM = `Agradrishti_${new Date().toISOString().slice(0, 19).replace(/:/g, '-')}.json`;
            if (window.showSaveFilePicker) { try { const HND = await showSaveFilePicker({ suggestedName: NAM, types: [{ accept: { 'application/json': ['.json'] } }] }); const WRT = await HND.createWritable(); await WRT.write(DAT); await WRT.close(); return; } catch {} }
            const URL_ = URL.createObjectURL(new Blob([DAT], { type: 'application/json' })); Object.assign(document.createElement('a'), { href: URL_, download: NAM }).click(); URL.revokeObjectURL(URL_);
        };

        RenderMatrix(); RenderChart(); RenderDist(); RenderManifest();
        $('SkeletonScreen').style.display = 'none'; $('AppMain').style.display = 'block';"""
    },

    "Schema": {
        "Engines": {"Class": str, "Service": str, "Traction": str, "Power": int, "MPS": int, "TareWeight": int, "Axles": int, "RegenEfficiency": float, "CL": int, "IA": int, "IB": int, "IC": int, "M12": int, "IOH": int, "POH": int, "IOHMD": int, "POHMD": int, "REKM": int, "FOR": float},
        "Events": {"Name": str, "Category": str, "NoticeWeeks": int, "RecoveryWeeks": int, "Window": (list, int), "Zones": (list, str), "Services": (list, str), "Severity": (list, float), "CautionSpeed": float, "BlockDuration": (list, float), "AnnualFrequency": float},
        "Rakes": {"RakeNo": str, "Trains": (list, str), "Design": str, "CDOs": (list, str), "Composition": (dict, int)},
        "Schedules": {"TrainNo": str, "Stops": (list, {"Station": str, "Arrival": int, "Departure": int, "Platform": int})},
        "Segments": {"Key": str, "Group": str, "Distance": float, "Line": int, "Signalling": str, "RulingGradient": int},
        "Stations": {"Code": str, "Name": str, "Category": str, "Zone": str, "Division": str, "Location": (list, float), "Platforms": int, "EPL": int},
        "Trains": {"TrainNo": str, "Name": str, "Type": str, "Frequency": (list, str)},
        "Wagons": {"Class": str, "Stock": str, "Design": str, "Accommodation": int | None, "AC": bool, "Capacity": float, "Length": float | None, "MPS": int | None, "TareWeight": float | None, "HotelLoad": float | None, "CL": int, "REKM": int}
    },

    "FS": {"Engines": ("Data/Engines.json", "Class", None), "Events": ("Data/Events.json", "Name", None), "Rakes": ("Data/Rakes.json", "RakeNo", None), "Schedules": ("Data/Schedules.json", "TrainNo", None), "Segments": ("Data/Segments.json", "Key", None), "Stations": ("Data/Stations.json", "Code", {"Schedules": "Stops|Station", "Segments": ["Key|0", "Key|1"] }), "Trains": ("Data/Trains.json", "TrainNo", {"Schedules": "TrainNo"}),"Wagons": ("Data/Wagons.json", "Class", None)}
}

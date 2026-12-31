import os, io, gc, logging, numpy, torch, scipy, orjson, uvicorn, jinja2
from fastapi import FastAPI
from fastapi.responses import HTMLResponse, Response
from Utilities import Configuration, Logger, Timer, Memory, Loader, Database, Transforms, Summary

# -------- TCNN -------- #
class TCNN(torch.nn.Module):
    __slots__ = ("_Log", "_T", "_D", "_TF", "_O", "_R", "_B", "_F", "_S", "_W", "_G", "_I", "_NT", "_H")
    def __init__(self, Device, _TF, I, O, NC=12):
        F, L, NT, H = I // (AN := Configuration["Analytics"])["Lookback"], AN["Lookback"], len(AN["Targets"]), AN["Horizon"]
        torch.manual_seed(Configuration["Simulation"]["Seed"])
        super().__init__()
        self._Log, self._T, self._R, self._D, self._TF, self._NT, self._H = Logger("TCNN", "ML"), Timer(), (F, L), Device, _TF, NT, H
        self._B = torch.nn.Sequential(torch.nn.Conv1d(F, 32, kernel_size=3, dilation=1), torch.nn.SiLU(), torch.nn.Conv1d(32, 48, kernel_size=3, dilation=2), torch.nn.SiLU(), torch.nn.Conv1d(48, 48, kernel_size=3, dilation=3), torch.nn.SiLU(), torch.nn.Dropout(0.0))
        self._F = torch.nn.Linear(NC, 96)
        self._S, self._W, self._G, self._I = torch.nn.Linear(48 + F + 2 * NT, O), torch.nn.Parameter(torch.zeros(NT, dtype=torch.float32, device=Device)), torch.nn.Parameter(torch.zeros(NT, dtype=torch.float32, device=Device)), torch.arange(NT, device=Device).repeat_interleave(H)
        torch.nn.init.zeros_(self._F.weight); torch.nn.init.zeros_(self._F.bias)
        torch.nn.init.zeros_(self._S.weight); torch.nn.init.zeros_(self._S.bias); self.to(Device)

    def forward(self, X, C):
        GM, BT = self._F(C).chunk(2, dim=1)
        H = self._B(X := X.view(-1, *self._R)).squeeze(-1) * (1.0 + GM) + BT
        return self._S(torch.cat((H, X[:, :, -1], X[:, :self._NT, -4:].mean(dim=-1), X[:, :self._NT, -1] - X[:, :self._NT, -2]), dim=1)) + torch.sigmoid(self._G)[self._I] * X[:, :self._NT, -1].repeat_interleave(self._H, dim=1)

    # -------- Fit -------- #
    def Fit(self, A, B, C):
        AN, CPU = Configuration["Analytics"], self._D.type == "cpu"
        torch.set_num_threads(max(1, (os.cpu_count() or 2) // 2)) if CPU else None
        (AT, BT), (AV, BV) = (A[:-(VW := min(max(1, int(A.shape[0] * 0.20)), max(AN["Lookback"] + AN["Horizon"] + 8, int(A.shape[0] * min(0.20, max(0.10, round(32.0 / max(1, A.shape[0]), 2)))))))], B[:-VW]), (A[-VW:], B[-VW:])
        BH = 1 << min(14, max(8, int(((WEP := max(1, ((AT.shape[0] - AN["Lookback"] - AN["Horizon"] + 1) // (STR := max(1, min(4, round(AT.shape[1] / 7500.0))))) * AT.shape[1])) / 350.0) * 1.4142).bit_length() - 1))
        self._B[-1].p = (DP := round(0.08 + 0.08 * min(1.0, 20.0 * (NP := sum(P.numel() for P in self.parameters())) / WEP), 3))  # type: ignore[attr-defined, reportAttributeAccessIssue]
        self._O = torch.optim.AdamW([{"params": list(self._B.parameters()) + list(self._F.parameters()), "weight_decay": (WD := min(1e-3, max(2e-4, round(0.35 / (WEP ** 0.5), 6))))}, {"params": self._S.parameters(), "lr": (LR := round(5e-4 * (BH / 1024.0) ** 0.5, 6)) * 1.5, "weight_decay": WD}, {"params": [self._W, self._G], "lr": LR * 2.5, "weight_decay": 0.0}], lr=LR, foreach=True)  # type: ignore[reportPrivateImportUsage]
        E = max(4, round((RE := min(63.0, max(28.0, 4800.0 * NP / WEP))) / (PT := max(5, round(0.11 * RE))))) * PT
        BTL, CLP, MD = round(0.25 * (4096.0 / BH) ** 0.125, 3), round((NP / 15000.0) ** 0.5, 2), round(2.2e-4 * (2048.0 / BH) ** 0.25, 6)
        TS, BEST, WAIT, BS = sum(-(-(min(AN["Chunk"], -(-((AT.shape[0] - EP % STR - AN["Lookback"] - AN["Horizon"] + 1) - W) // STR)) * AT.shape[1]) // BH) for EP in range(E) for W in range(0, AT.shape[0] - EP % STR - AN["Lookback"] - AN["Horizon"] + 1, AN["Chunk"] * STR)), float("inf"), 0, None
        S, RP = torch.optim.lr_scheduler.CosineAnnealingLR(self._O, T_max=TS, eta_min=LR * 0.01), torch.optim.lr_scheduler.ReduceLROnPlateau(self._O, mode="min", factor=0.5, patience=max(2, PT // 3), threshold=MD)

        NTT, CD = C.shape[0], torch.as_tensor(C, dtype=torch.float32, device=self._D)
        XB, YB = torch.empty((BH, self._R[0] * self._R[1]), dtype=torch.float32), torch.empty((BH, self._S.out_features), dtype=torch.float32)
        XD, YD = (XB, YB) if CPU else (torch.empty_like(XB, device=self._D), torch.empty_like(YB, device=self._D))
        self._Log.Metrics("Architecture: LR: %s | DR: %s | WD: %s | BS: %s | EP: %s | PT: %s | TS: %s | STR: %s | SPL: [%s / %s] | B: %s | GC: %s | MD: %s", LR, DP, WD, BH, E, PT, TS, STR, AT.shape[0], AV.shape[0], BTL, CLP, MD)
        with Loader(TS, "Training TCNN") as LD:
            for EP in range(E):
                self.train(); EL, ST, SN, OFF = torch.zeros((), device=self._D), 0, 0, 0
                for XC, YC in self._TF.Window(AT[EP % STR:], BT[EP % STR:], K = STR):
                    for I in range(0, XC.shape[0], BH):
                        self._O.zero_grad(set_to_none=True); ST += 1; M = min(BH, XC.shape[0] - I); SN += M
                        X1, Y1, C1 = (XB[:M].copy_(XC[I:I+M]), YB[:M].copy_(YC[I:I+M]), CD[(torch.arange(OFF + I, OFF + I + M, device=self._D)) % NTT]) if CPU else (XD[:M].copy_(XB[:M].copy_(XC[I:I+M])), YD[:M].copy_(YB[:M].copy_(YC[I:I+M])), CD[(torch.arange(OFF + I, OFF + I + M, device=self._D)) % NTT])
                        LS = ((RL := torch.nn.functional.smooth_l1_loss(self(X1, C1), Y1, beta=BTL, reduction="none")) * torch.exp(-0.10 * (W := self._W - self._W.mean())[self._I]) + RL.detach().mean() * (0.10 * W[self._I])).mean(); EL += RL.detach().mean() * M
                        LS.backward(); torch.nn.utils.clip_grad_norm_(self.parameters(), CLP); self._O.step(); S.step(); LD.Advance(L = float(RL.detach().mean()) if not ST & 31 else None, E = f"{EP+1}/{E}")
                    OFF += XC.shape[0]; del XC, YC

                self.eval(); VLT, VN, OFF = torch.zeros(self._NT, device=self._D), 0, 0
                with torch.no_grad():
                    for XC, YC in self._TF.Window(AV, BV):
                        for I in range(0, XC.shape[0], BH):
                            M = min(BH, XC.shape[0] - I); VN += M
                            X1, Y1, C1 = (XB[:M].copy_(XC[I:I+M]), YB[:M].copy_(YC[I:I+M]), CD[(torch.arange(OFF + I, OFF + I + M, device=self._D)) % NTT]) if CPU else (XD[:M].copy_(XB[:M].copy_(XC[I:I+M])), YD[:M].copy_(YB[:M].copy_(YC[I:I+M])), CD[(torch.arange(OFF + I, OFF + I + M, device=self._D)) % NTT])
                            VLT += torch.nn.functional.smooth_l1_loss(self(X1, C1), Y1, beta=BTL, reduction="none").reshape(M, self._NT, self._H).mean(dim=2).sum(dim=0)
                        OFF += XC.shape[0]; del XC, YC

                ELV, VLT = float(EL) / max(SN, 1), (VLT / max(VN, 1)).detach().cpu(); VL = float(VLT.mean()); RP.step(VL); LD.Advance(0, L=ELV, E=f"{EP+1}/{E}")
                BEST, WAIT, BS = (VL, 0, {K: V.clone() for K, V in self.state_dict().items()}) if BEST - VL > MD else (BEST, WAIT + 1, BS)
                self._Log.Step("E: [%d/%d] | L: [%.5f / %.5f] | VT: [%s] | W: [%s] | G: [%s] | LR: %.5f | P: [%d/%d] | T: [%s]", EP + 1, E, ELV, VL, ", ".join(f"{float(X):.4f}" for X in VLT), ", ".join(f"{float(X):.2f}" for X in torch.exp(-0.10 * (self._W - self._W.mean())).detach().cpu()), ", ".join(f"{float(X):.2f}" for X in torch.sigmoid(self._G).detach().cpu()), self._O.param_groups[0]["lr"], WAIT, PT, self._T.Split())
                if WAIT >= PT: break

        del XB, YB, XD, YD, CD; gc.collect()
        self.load_state_dict(BS) if BS else None

    # -------- Predict -------- #
    @torch.no_grad()
    def Predict(self, A, B, C, Session):
        self.eval(); BH, AN = (C_AN := Configuration["Analytics"])["SessionChunk"], C_AN
        (NI, NC_IN), IS, NT = (Session.get_inputs()[0].name, Session.get_inputs()[1].name), self._R, A.shape[1]
        N, L, H = (NW := A.shape[0] - AN["Lookback"] - AN["Horizon"] + 1) * NT, len(AN["Targets"]), AN["Horizon"]
        AE, TPH, YTH, S, W0, OFF = torch.zeros(L), torch.empty((NW, NT, L)), torch.empty((NW, NT, L)), AN["Lookback"] - 1, 0, 0
        XB, CB, PB = numpy.empty((BH, *IS), dtype=numpy.float32), numpy.empty((BH, C.shape[1]), dtype=numpy.float32), numpy.empty((min(AN["Chunk"], NW) * NT, self._S.out_features), dtype=numpy.float32)
        with Loader(sum(-(-(min(AN["Chunk"], NW - W) * NT) // BH) for W in range(0, NW, AN["Chunk"])), "Evaluating TCNN") as LD:
            for XC, YC in self._TF.Window(A, B):
                CN, CW, PC = (XC := XC.numpy()).shape[0], XC.shape[0] // NT, PB[:XC.shape[0]]
                for I in range(0, CN, BH):
                    M = min(BH, CN - I); XB[:M] = XC[I:I+M].reshape(M, *IS); XB[M:] = XB[M - 1]
                    CB[:M] = C[numpy.arange(OFF + I, OFF + I + M) % NT]; CB[M:] = CB[M - 1]
                    PC[I:I+M] = Session.run(None, {NI: XB, NC_IN: CB})[0][:M]; LD.Advance()
                TPH[W0:W0 + CW] = (PM := torch.from_numpy(PC).reshape(CW, NT, L, H).mean(dim=-1))
                YTH[W0:W0 + CW] = (YM := YC.reshape(CW, NT, L, H).mean(dim=-1))
                AE.add_((PM - YM).abs_().sum(dim=(0, 1))); W0 += CW; OFF += CN; del XC, YC, PM, YM
        del XB, CB, PB
        BP = torch.zeros((NW, NT, L))
        for K in range(1, H + 1): BP.add_(torch.as_tensor(B[S + K:S + K + NW], dtype=torch.float32))
        BP = BP.div_(H).sub_(YL := torch.as_tensor(B[S:S + NW], dtype=torch.float32)).abs_().mean(dim=(0, 1))
        MASE = (1.0 - AE.div_(N).div_(BP.clamp_min_(1e-8))).clamp_(0.0, 1.0)
        CONC = (((RP := (TPH - YL).argsort(dim=1).argsort(dim=1).to(torch.float32).sub_(NT * 0.5)) * (RY := (YTH - YL).argsort(dim=1).argsort(dim=1).to(torch.float32).sub_(NT * 0.5))).sum(dim=1).div_((RP.pow_(2).sum(dim=1).mul_(RY.pow_(2).sum(dim=1))).sqrt_().clamp_min_(1e-8))).mean(dim=0).clamp_(0.0, 1.0); del YL, RP, RY
        QP, QY = torch.quantile(TPH.reshape(-1, L), QS := torch.tensor([0.1, 0.25, 0.5, 0.75, 0.9]), dim=0), torch.quantile(YTH.reshape(-1, L), QS, dim=0)
        WASS = (1.0 - (QP - QY).abs_().mean(dim=0).div_((QY[3] - QY[1]).clamp_min_(1e-8))).clamp_(0.0, 1.0); del QS, QP, QY
        YTT, TPT = YTH > torch.quantile(YTH, 0.90, dim=1, keepdim=True), TPH > torch.quantile(TPH, 0.90, dim=1, keepdim=True)
        SENS = (TPT & YTT).sum(dim=(0, 1), dtype=torch.float32).div_((YTN := YTT.sum(dim=1, dtype=torch.float32)).sum(dim=0).clamp_min_(1.0)).clamp_(0.0, 1.0); del TPT
        DISC = (((((REL := torch.gather(YTT.to(torch.float32), 1, ORD := TPH.argsort(dim=1, descending=True))).cumsum(dim=1).div_(torch.arange(1, NT + 1, dtype=torch.float32)[None, :, None])).mul_(REL)).sum(dim=1).div_(YTN.clamp_min_(1.0)).mean(dim=0) - 0.10) / 0.90).clamp_(0.0, 1.0)
        del TPH, YTH, YTT, YTN, ORD, REL
        return MASE, CONC, DISC, WASS, SENS

# -------- Simulation Engine -------- #
class SimulationEngine:
    __slots__ = ("_Log", "_RNG", "_T", "_M", "_TF", "_Snapshot", "_NWeeks", "_ANWeeks")

    @property
    def Snapshot(self): return self._Snapshot

    def __init__(self, Encodings, Graph, Engines, Events, Rakes, Schedules, Segments, Stations, Trains, Wagons):
        self._Log = Logger("Simulation", "ML")
        self._Snapshot = {"Encodings": Encodings, "Instances": {"Engines": Engines, "Events": Events, "Rakes": Rakes, "Schedules": Schedules, "Segments": Segments, "Stations": Stations, "Trains": Trains, "Wagons": Wagons, "Graph": Graph}, "Tensors": {}}
        self._RNG, self._T, self._M, self._TF = numpy.random.default_rng((SC := Configuration["Simulation"])["Seed"]), Timer(), Memory(), Transforms(self._Snapshot["Encodings"])
        self._NWeeks = NW = ((SW := SC["SimulationWindow"])[1] - SW[0] + 1) * 52
        self._ANWeeks = (numpy.arange(NW) % 52) + 1
        self._BuildInstances()
        self._BuildTensors()

# -------- Build Instances -------- #
    def _BuildInstances(self):
        NPT, NST, NEV, MKC, SRV, EMP, ENGC = ((INS := self.Snapshot["Instances"])["Trains"]["Frequency"].sum(), INS["Stations"]["Code"].size, INS["Events"]["Name"].size) + self._TF.Quantize((C := Configuration["Simulation"])["Market"], C["Services"], C["EngineMappings"], C["Engines"])
        FRS = numpy.flatnonzero(numpy.char.startswith((ENC := self.Snapshot["Encodings"])["Configuration"]["ServiceNames"]["Reverse"], "Freight"))
        FM = numpy.isin(TS := ENC["Configuration"]["TrainServices"]["Forward"], FRS); FI = numpy.flatnonzero(FM); MKCT = MKC["Traffic"]["Trains"]
        FTT = self._RNG.choice(FI, size = (NFTB := max(1, (round((FQ := round(C["Freight"]["Share"] * NPT)) / max(float(MKCT[FM, :2].mean()) * 2.8, 1.0))))), p = (FD := MKCT[FI][:, 1]) / numpy.maximum(FD.sum(), 1e-8))
        FFREQ = numpy.minimum(7, numpy.maximum(1, numpy.round(2.8 * self._RNG.uniform((MI := MKCT[FTT])[:, 0], MI[:, 1])))).astype(numpy.intp)
        if (DF := int(FFREQ.sum()) - FQ): FFREQ[numpy.flatnonzero(FFREQ > 1 if DF > 0 else FFREQ < 7)[:abs(DF)]] -= 1 if DF > 0 else -1
        NE, NW = int(((NPT + (NFT := int(FFREQ.sum()))) / numpy.maximum((MKE := MKC["Haulage"]["Engines"])[..., 2] @ MKE[..., 3], 1e-6)) / numpy.maximum(1.0 - MKE[..., 0] @ MKE[..., 3] - 0.08, 0.1) / 1.05), int((INS["Rakes"]["Composition"].sum() + NFT * 45 * (FRC := C["Freight"])["Cycle"] / 7) * 1.20)
        EY, WY, EV = ((SW := C["SimulationWindow"])[1] - (self._RNG.beta(2.0, 3.8, size = NE) * 35).astype(int)).clip(SW[1] - 35, SW[1]), (SW[1] - (self._RNG.beta(2.0, 4.2, size = NW) * 35).astype(int)).clip(SW[1] - 35, SW[1]), (numpy.where((EW := INS["Events"]["Window"])[:, 0:1] > EW[:, 1:], (self._ANWeeks >= EW[:, 0:1]) | (self._ANWeeks <= EW[:, 1:]), (self._ANWeeks >= EW[:, 0:1]) & (self._ANWeeks <= EW[:, 1:])) & (self._RNG.random((NEV, self._NWeeks)) <= INS["Events"]["AnnualFrequency"][:, None] / 52.0)).nonzero()
        MKW = MKC["Haulage"]["Wagons"]
        (EC := self._RNG.choice(BEC := INS["Engines"]["Class"].shape[0], size = NE, p = MKE[..., 3])).sort(); WC = self._RNG.integers(0, (IW := INS["Wagons"])["Class"].shape[0], size = NW); EY = EY.clip(SW[1] - INS["Engines"]["CL"][EC] // 52, SW[1]); WY = WY.clip(SW[1] - IW["CL"][WC] // 52, SW[1])
        self._TF.Encode(("Engines", "RoadNumber", (ENGC[EC] + (numpy.arange(NE) - numpy.pad(numpy.cumsum(numpy.bincount(EC, minlength = BEC)), (1, 0))[EC])).astype(str)), ("Wagons", "WagonNumber", ((WB := (WK := (WC + 10) * 10**9 + (INS["Stations"]["Zone"][(DPT := self._RNG.integers(0, NST, size = NW))].astype(numpy.int64) + 1) * 10**7 + (WY % 100) * 10**5) + (numpy.argsort(O := numpy.argsort(WK, kind = "stable")) - numpy.searchsorted(WK[O], WK)) * 10) + (10 - ((sum((WB // (10 ** I) % 10) * WT for I, WT in enumerate((1, 3, 1, 3, 1, 3, 1, 3, 1, 3)))) % 10)) % 10).astype(str)))

        INS["Engines"], INS["Wagons"], INS["Events"] = self._TF.Quantize(
            {**(ED := {K: V[EC] for K, V in INS["Engines"].items()}), "Class": EC, "RoadNumber": ENC["Engines"]["RoadNumber"]["Forward"], "Shed": (SHD := numpy.flatnonzero(((CAT := INS["Stations"]["Category"]) >= 3) & (CAT <= 4)))[self._RNG.integers(0, numpy.maximum(SHD.size, 1), size = NE)], "CommissioningYear": EY, "Kilometrage": (SW[1] - EY) * ED["REKM"] * self._RNG.uniform(0.85, 1.15, size = NE), "PLC": (LR := (SW[1] - EY) * 52 / ED["CL"]), "FOR": self._RNG.poisson((SW[1] - EY) * ED["FOR"]), "HaulageTariff": ED["Haulage"], "FR": ED["FOR"], "State": numpy.where(LR > 0.85, 2, 0)},
            {**(WD := {K: V[WC] for K, V in IW.items()}), "WagonNumber": ENC["Wagons"]["WagonNumber"]["Forward"], "Depot": DPT, "CommissioningYear": WY, "Kilometrage": (SW[1] - WY) * WD["REKM"] * self._RNG.uniform(0.85, 1.15, size = NW), "PLC": (WLR := (SW[1] - WY) * 52 / WD["CL"]), "FOR": self._RNG.poisson((SW[1] - WY) * WD["FOR"]), "HaulageTariff": MKW[WC], "FR": WD["FOR"], "State": numpy.where(WLR > 0.92, 2, 0)},
            {**(EVD := {K: V[EV[0]] for K, V in INS["Events"].items()}), "Window": (EV[1] + 1)[:, None], "Severity": self._RNG.uniform(EVD["Severity"][:, 0], EVD["Severity"][:, 1]), "BlockDuration": self._RNG.uniform(EVD["BlockDuration"][:, 0], EVD["BlockDuration"][:, 1])}
        )
        del ED, WD, EVD, SHD, CAT, LR, WLR, WB, DPT, FRS, FM, FI, FD, MI, EW, MKE, EV

        (PE := numpy.empty(NE, dtype = numpy.intp))[ENC["Engines"]["RoadNumber"]["Forward"]] = numpy.arange(NE); ENC["Engines"]["RoadNumber"]["Position"] = PE
        (PW := numpy.empty(NW, dtype = numpy.intp))[ENC["Wagons"]["WagonNumber"]["Forward"]] = numpy.arange(NW); ENC["Wagons"]["WagonNumber"]["Position"] = PW
        del PE, PW

        FWP = MKW[:, 3] * ~numpy.isin(ENC["Wagons"]["Design"]["Reverse"][IW["Design"]], C["Passenger"]); FWP /= FWP.sum()
        FRK, FNC = self._RNG.choice((22, 42, 45, 58), size = NFTB, p = (0.10, 0.25, 0.20, 0.45)), numpy.arange(4) < self._RNG.integers(2, 5, size = (NFTB, 1))
        FWCS, FWCMASK, FPC = numpy.argsort(self._RNG.gumbel(size = (NFTB, 50)) + numpy.log(FWP), axis = 1)[:, :-5:-1], FNC.ravel(), numpy.maximum(1, FRK[:, None] // numpy.maximum(FNC.sum(axis = 1, keepdims = True), 1)) * FNC
        (FSTA := numpy.zeros((NFTB, FRC["Hops"]), dtype = numpy.intp))[:, 0] = self._RNG.choice(NST, size = NFTB, p = (SP := numpy.maximum(INS["Stations"]["LoopLines"], 0).astype(numpy.float64) ** 1.5) / SP.sum())

        ENC["Trains"]["Name"], ENC["Trains"]["Type"] = self._TF.Quantize({"Forward": (IT := INS["Trains"])["Name"] + 1, "Reverse": numpy.concatenate((("",), ENC["Trains"]["Name"]["Reverse"]))}, {"Forward": numpy.concatenate((numpy.searchsorted((TTN := ENC["Configuration"]["TrainTypes"]["Reverse"]), ENC["Trains"]["Type"]["Reverse"])[IT["Type"]], FTT)), "Reverse": TTN})
        self._TF.Encode(("Trains", "TrainNo", numpy.concatenate((ENC["Trains"]["TrainNo"]["Reverse"], numpy.arange(70001, 70001 + NFTB).astype(str)))))
        INS["Trains"] |= self._TF.Quantize({"TrainNo": ENC["Trains"]["TrainNo"]["Forward"], "Name": numpy.concatenate((ENC["Trains"]["Name"]["Forward"], numpy.zeros(NFTB, dtype = ENC["Trains"]["Name"]["Forward"].dtype))), "Type": ENC["Trains"]["Type"]["Forward"], "Service": numpy.concatenate((IT["Service"], (FSVC := TS[FTT]))), "Priority": numpy.concatenate((IT["Priority"], SRV["Priorities"][FSVC])),
            "Demand": numpy.concatenate((IT["Demand"], ((FWC := scipy.sparse.csc_array((FPC.ravel()[FWCMASK], (numpy.repeat(numpy.arange(NFTB), 4)[FWCMASK], FWCS.ravel()[FWCMASK])), shape = (NFTB, 50))) @ (TW := IW["TareWeight"]))[:, None] + (FWC @ (IW["Axles"] * IW["MaxAxleLoad"] - TW))[:, None] * MKCT[FTT][:, :2])), "Frequency": numpy.concatenate((IT["Frequency"], FFREQ)), "WagonComposition": scipy.sparse.vstack((IT["WagonComposition"], FWC))})
        del FWC, FWCS, FWCMASK, FPC, FWP, FRK, FNC, SP, TW, FSVC, TTN, MKW

        SG, G = INS["Segments"], INS["Graph"]["Adjacency"]
        IP = CU = D = K = NB = None
        for I in range(1, FRC["Hops"]):
            NB = G.indices[(IP := G.indptr[(CU := FSTA[:, I - 1])]) + (K := self._RNG.integers(0, D := G.indptr[CU + 1] - IP))]
            FSTA[:, I] = numpy.where((NB == FSTA[:, max(I - 2, 0)]) & (D > 1), G.indices[IP + (K + 1) % D], NB)
        FPI = SG["SO"][numpy.searchsorted(SG["SK"], numpy.minimum(FSTA[:, :-1], FSTA[:, 1:]) * numpy.uint32(NST) + numpy.maximum(FSTA[:, :-1], FSTA[:, 1:]))]
        FS = numpy.maximum((numpy.cumsum(SG["Distance"][FPI], axis = 1) <= self._RNG.uniform(*FRC["Lead"], size = (NFTB, 1))).sum(axis = 1), 1) + 1
        ARR = self._RNG.uniform(0.0, 10080.0, size = (NFTB, 1)) + numpy.pad(numpy.cumsum(SG["TravelTime"][FPI] * (60.0 / FRC["SF"]) + (DW := self._RNG.uniform(*FRC["Detention"], size = (NFTB, FRC["Hops"])) * (INS["Stations"]["LoopLines"][FSTA] > 0) * (self._RNG.random((NFTB, FRC["Hops"]), dtype = numpy.float32) < -numpy.expm1(-numpy.pad(SG["Distance"][FPI], ((0, 0), (1, 0))) / FRC["HS"])))[:, :-1], axis = 1), ((0, 0), (1, 0)))
        FM = numpy.arange(FRC["Hops"]) < FS[:, None]
        INS["Schedules"] = self._TF.Quantize({"Station": numpy.concatenate(((IS := INS["Schedules"])["Station"], FSTA[FM])), "Arrival": numpy.concatenate((IS["Arrival"], numpy.rint(ARR[FM]).astype(IS["Arrival"].dtype))), "Departure": numpy.concatenate((IS["Departure"], numpy.rint((ARR + DW)[FM]).astype(IS["Departure"].dtype))), "Day": numpy.concatenate((IS["Day"], ((numpy.rint((ARR + DW)[FM]) // 1440).astype(IS["Day"].dtype) % 7))), "Platform": numpy.concatenate((numpy.maximum(1, IS["Platform"]) if "Platform" in IS else numpy.ones(IS["Station"].shape[0], dtype = IS["Arrival"].dtype), numpy.maximum(1, self._RNG.integers(1, numpy.maximum(INS["Stations"]["Platforms"][FSTA[FM]], 1) + 1)).astype(IS["Arrival"].dtype))), "Offsets": numpy.concatenate((IS["Offsets"], IS["Offsets"][-1] + numpy.cumsum(FS)))})
        INS["Trains"]["DM"] = numpy.concatenate((IT["DM"], (((K := numpy.arange(7)) < FFREQ[:, None]) << ((ARR[:, :1] // 1440).astype(numpy.intp) + K * 7 // FFREQ[:, None]) % 7).sum(axis = 1)))
        SG |= self._TF.Quantize({"PI": numpy.concatenate((SG["PI"], FPI[FM[:, 1:]])), "PT": numpy.concatenate((SG["PT"], numpy.broadcast_to(IS["Offsets"].size - 1 + numpy.arange(NFTB)[:, None], FPI.shape)[FM[:, 1:]])), "PS": numpy.concatenate((SG["PS"], ((IS["Offsets"][-1] + numpy.cumsum(FS) - FS)[:, None] + numpy.arange(FPI.shape[1]))[FM[:, 1:]]))})
        del FSTA, FPI, FS, FM, ARR, DW, G, IP, CU, D, K, NB, IS, IT, FTT, FFREQ, MKCT, FRC, SG

        TI = numpy.repeat(numpy.arange((TTP := INS["Trains"]["Type"]).size), INS["Trains"]["Frequency"])
        DEL = (4.0 + 36.0 * SRV["Priorities"][TS[TTP[TI]]] / numpy.maximum(SRV["Priorities"].max(), 1.0)).astype(numpy.float32)

        SCHO, SCHA, SCHD = INS["Schedules"]["Offsets"].astype(numpy.intp), INS["Schedules"]["Arrival"].astype(numpy.float32), INS["Schedules"]["Departure"].astype(numpy.float32)
        SPPR = numpy.zeros(SCHA.size, dtype = numpy.float32)
        for SI in range(SCHO.size - 1):
            A0, A1 = int(SCHO[SI]), int(SCHO[SI + 1])
            if A1 - A0 > 1:
                RRQ, DWC, CRY = numpy.maximum(SCHA[A0 + 1:A1] - SCHD[A0:A1 - 1], 0.0), numpy.maximum(SCHD[A0 + 1:A1] - SCHA[A0 + 1:A1], 0.0), 0.0
                for KJ in range(RRQ.size): CRY = max(0.0, CRY + 0.15 * float(RRQ[KJ]) - 0.25 * max(float(DWC[KJ]) - 2.0, 0.0)); SPPR[A0 + 1 + KJ] = CRY
                del RRQ, DWC, CRY
        if SCHO.size > 1: DEL += 0.25 * SPPR[SCHO[1:] - 1][TI]
        del SCHO, SCHA, SCHD, SPPR

        if (RKL := (RK := INS["Rakes"])["Trains"]).size > 1:
            (LKM := numpy.ones(RKL.size - 1, dtype = bool))[RK["Trains|Offsets"][1:-1].astype(numpy.intp) - 1] = False
            LKI, LKO = RKL[:-1][LKM].astype(numpy.intp), RKL[1:][LKM].astype(numpy.intp)
            TMD = numpy.bincount(TI, weights = DEL, minlength = TTP.size) / numpy.maximum(INS["Trains"]["Frequency"], 1)
            GAP = ((INS["Schedules"]["Departure"][INS["Schedules"]["Offsets"][:-1]][LKO] - INS["Schedules"]["Arrival"][INS["Schedules"]["Offsets"][1:] - 1][LKI]) % 1440.0)
            TMD[LKO] += 0.35 * numpy.maximum(0.0, (TMD[LKI] + 180.0) - GAP)
            DEL += 0.5 * TMD[TI]
            del LKM, LKI, LKO, TMD, GAP
        del RKL, RK

        ECR = ENC["Engines"]["Class"]["Reverse"]; ECS = numpy.argsort(ECR); ECRS = ECR[ECS]; NP = ENC["Configuration"]["NominatedPower"]
        INS["Trains"] = self._TF.Quantize({**({K: V[TI] for K, V in INS["Trains"].items()}), "Timetable": TI, "Day": numpy.argsort(~(INS["Trains"]["DM"][:, None] >> numpy.arange(7)) & 1, axis = 1, kind = "stable")[TI, numpy.arange(TI.size) - numpy.searchsorted(TI, TI)], "Delay": DEL, "Arrival": INS["Schedules"]["Arrival"][INS["Schedules"]["Offsets"][1:] - 1][TI] + DEL, "Departure": INS["Schedules"]["Departure"][INS["Schedules"]["Offsets"][:-1]][TI] + DEL, "Traffic": 0.5 * ((TRFT := MKC["Traffic"]["Trains"][TTP[TI]])[:, 0] + TRFT[:, 1]),
            "Engines": (TEN := numpy.where(EMP["TractionCount"][TTP[TI]][:, None] > numpy.arange(2), (AE := numpy.nonzero(INS["Engines"]["State"] < 2)[0])[(AECO := numpy.pad(numpy.cumsum(numpy.bincount(EC[AE], minlength = BEC)), (1, 0)))[ECL := ECS[numpy.clip(numpy.searchsorted(ECRS, NP["Reverse"][NP["Forward"][TTP[TI]]]), 0, max(ECRS.size - 1, 0))]][:, None] + (self._RNG.random((TTP.size, 2))[TI] * numpy.maximum(1, AECO[ECL + 1] - AECO[ECL])[:, None]).astype(numpy.intp)], -1)),
            "Wagons": (TWA := (AW := numpy.nonzero(INS["Wagons"]["State"] < 2)[0])[(AWCO := numpy.pad(numpy.cumsum(numpy.bincount(WC[AW], minlength = IW["Class"].shape[0] + 1)), (1, 0)))[WCC := numpy.repeat((WCP := INS["Trains"]["WagonComposition"]).indices, WCP.data)] + ((numpy.arange(WCC.size) - numpy.searchsorted(WCC, WCC)) % numpy.maximum(1, AWCO[WCC + 1] - AWCO[WCC]))])})
        del ECR, ECS, ECRS, NP, TRFT, DEL

        TDUR = (INS["Schedules"]["Arrival"][INS["Schedules"]["Offsets"][1:] - 1] - INS["Schedules"]["Departure"][INS["Schedules"]["Offsets"][:-1]])[TI]
        EB = numpy.bincount(TEN[:, 0][(TM := TEN[:, 0] >= 0)], weights = TDUR[TM], minlength = NE)
        if (OT := numpy.flatnonzero(numpy.isin(TEN[:, 0], numpy.flatnonzero(EB > (WPM := 7 * 24 * 60) * 0.80)))).size and (UDA := numpy.flatnonzero(UDM := (EB < WPM * 0.40) & (INS["Engines"]["State"] < 2))).size:
            UDCO = numpy.pad(numpy.cumsum(numpy.bincount(EC[UDM], minlength = BEC)), (1, 0)); AVI = numpy.flatnonzero(INS["Engines"]["State"] < 2); CP = numpy.bincount(EC[AVI], weights = INS["Engines"]["Power"][AVI], minlength = BEC) / numpy.maximum(numpy.bincount(EC[AVI], minlength = BEC), 1)
            for SL, SI in ((0, OT), (1, OT[EMP["TractionCount"][TTP[TI[OT]]] > 1])):
                for IDX in SI:
                    if (OLD := int(TEN[IDX, SL])) < 0: continue
                    OC = int(EC[OLD]); OP, OE = int(UDCO[OC]), int(UDCO[OC + 1])
                    PICK = int(UDA[OP + int(self._RNG.integers(0, OEI))]) if (OEI := OE - OP) > 0 else int(AVI[int(numpy.argmin(numpy.abs(INS["Engines"]["Power"][AVI] - CP[OC])))])
                    TEN[IDX, SL] = PICK; EB[OLD] = max(0.0, float(EB[OLD]) - float(TDUR[IDX])); EB[PICK] += float(TDUR[IDX])
            del UDCO, AVI, CP, UDA, UDM, OT

        if (ELK := numpy.flatnonzero(TEN[:, 0] >= 0)).size > 1:
            EO = ELK[numpy.lexsort((INS["Trains"]["Departure"][ELK] % 1440.0, TEN[ELK, 0]))]
            SM = (TEN[EO[:-1], 0] == TEN[EO[1:], 0]) & (((INS["Trains"]["Departure"][EO[1:]] - INS["Trains"]["Arrival"][EO[:-1]]) % 1440.0) < 240.0)
            KD = 0.25 * numpy.maximum(0.0, (INS["Trains"]["Arrival"][EO[:-1]][SM] % 1440.0 + 90.0) - (INS["Trains"]["Departure"][EO[1:]][SM] % 1440.0))
            INS["Trains"]["Delay"][EO[1:][SM]] += KD; INS["Trains"]["Arrival"][EO[1:][SM]] += KD
            del EO, SM, KD, ELK

        INS["Trains"]["Engines"], INS["Trains"]["Wagons"] = self._TF.Quantize(TEN, INS["Wagons"]["WagonNumber"][TWA])
        ME, MW = numpy.unique(TEN[TEN >= 0]), numpy.unique(TWA); INS["Engines"]["State"][ME[INS["Engines"]["State"][ME] == 0]] = 1; INS["Wagons"]["State"][MW[INS["Wagons"]["State"][MW] == 0]] = 1
        (PT := numpy.zeros(ENC["Trains"]["TrainNo"]["Reverse"].size, dtype = numpy.intp))[INS["Trains"]["TrainNo"]] = numpy.arange(INS["Trains"]["Type"].size); ENC["Trains"]["TrainNo"]["Position"] = PT
        NSCH = int(INS["Schedules"]["Offsets"].size) - 1
        del AE, AECO, ECL, AW, AWCO, WCC, WCP, TEN, TWA, TDUR, EB, ME, MW, PT, TI, TTP, TM, EC, WC, EY, WY, INS, ENC, MKC, SRV, EMP, ENGC, TS, IW
        self._Log.Metrics("Instances: Engine: %s | Wagon: %s | Train: [P: %s | F: %s] | Station: %s | Schedules: %s | Event: %s | Memory: [%s] | Time: [%s]", NE, NW, NPT, NFT, NST, NSCH, NEV, self._M.Split(), self._T.Split())

# -------- Build Tensors -------- #
    def _BuildTensors(self):
        ENV, SZN, EVT, MNC, NSE = self._TF.Quantize((C := Configuration["Simulation"])["Environment"], C["Seasonality"], (INS := self.Snapshot["Instances"])["Events"], C["Maintenance"]["Segments"], C["Noise"])
        PR, TFQ = (IT := INS["Trains"])["Priority"][UI := numpy.searchsorted(IT["Timetable"], numpy.arange(NTT := (SCH := INS["Schedules"])["Offsets"].size - 1))], IT["Frequency"][UI]
        WI = numpy.arange(min((IW := INS["Wagons"])["Length"].size, 50))
        WL = (WC := IT["WagonComposition"][UI][:, :WI.size]) @ IW["Length"][WI]
        BC = scipy.sparse.csr_array((numpy.ones((SIPT := (SI := INS["Segments"])["PT"]).size, dtype = numpy.float32), (SIPT, numpy.arange(SIPT.size))), shape = (NTT, SIPT.size))
        TZ, TC = INS["Stations"]["Zone"][SCH["Station"][SCH["Offsets"][:-1]]].astype(numpy.intp), int((NW := self._NWeeks) * Configuration["Analytics"]["Split"])

        # -------- Simulation Tensors: Weather & Seasonality -------- #
        ANM = self._RNG.standard_normal((NW, ENV.shape[0], 2), dtype = numpy.float32) * (numpy.sqrt(1.0 - (PHI := numpy.asarray(NSE["Persistence"], dtype = numpy.float32)) ** 2) * numpy.asarray(NSE["Weather"], dtype = numpy.float32))
        for I in range(1, NW): ANM[I] += PHI * ANM[I - 1]
        Weather = numpy.empty((NW, ENV.shape[0], 2), dtype = numpy.float32)
        Weather[..., 0] = numpy.log1p(0.5 * (ENV[:, 0, 0] + ENV[:, 0, 1]) * numpy.maximum(1.0 + ANM[..., 0], 0.0) * numpy.sin(2.0 * numpy.pi * ((AW := (numpy.arange(NL := NW + (HH := Configuration["Analytics"]["Horizon"])) % 52.0) + 1.0)[:NW, None] - 17.0) / 52.0 + SZN[:ENV.shape[0], 2][None, :] * 0.5).clip(0.0) ** 2)
        Weather[..., 1] = numpy.clip(0.5 * (ENV[:, 1, 0] + ENV[:, 1, 1]) + (ENV[:, 1, 1] - ENV[:, 1, 0]) * (0.5 * numpy.sin(2.0 * numpy.pi * (AW[:NW, None] - 8.0) / 52.0) + ANM[..., 1]), ENV[:, 1, 0], ENV[:, 1, 1])
        del ANM; Weather /= numpy.maximum((WMAX := Weather[:TC].max(axis = (0, 1), keepdims = True)), 1e-8)

        SRCL = numpy.log1p(0.5 * (ENV[:, 0, 0] + ENV[:, 0, 1]) * numpy.sin(2.0 * numpy.pi * (AW[:, None] - 17.0) / 52.0 + SZN[:ENV.shape[0], 2][None, :] * 0.5).clip(0.0) ** 2) / max(float(WMAX[0, 0, 0]), 1e-8)
        STCL = (0.5 * (ENV[:, 1, 0] + ENV[:, 1, 1]) + (ENV[:, 1, 1] - ENV[:, 1, 0]) * (0.5 * numpy.sin(2.0 * numpy.pi * (AW[:, None] - 8.0) / 52.0))) / max(float(WMAX[0, 0, 1]), 1e-8)
        del WMAX

        Seasonality = numpy.empty((NL, SZN.shape[0]), dtype = numpy.float32)
        Seasonality[:] = SZN[:, 0] + SZN[:, 1] * numpy.cos((T := 2.0 * numpy.pi * AW[:, None] / 52.0) + SZN[:, 2]) + SZN[:, 3] * numpy.cos(2.0 * T + SZN[:, 4])
        Seasonality -= SZN[:, 0]

        # -------- Simulation Tensors: Realized Events & Spatio-Temporal Demand -------- #
        AGE = numpy.arange(1, NL + 1)[:, None] - EVT["Window"].reshape(1, -1)
        ECP = numpy.where((AGE >= 0) & (AGE < (RCV := numpy.maximum(EVT["RecoveryWeeks"].reshape(1, -1), 1))), 1.0 - AGE / RCV, 0.0).astype(numpy.float32)
        EH, DMD, PLN = self._TF.Quantize(ECP * EVT["Severity"].reshape(1, -1), numpy.isin(EVT["Category"], numpy.searchsorted(self.Snapshot["Encodings"]["Events"]["Category"]["Reverse"], ("TrafficSlump", "TrafficSurge", "WeatherDisruption"))).astype(numpy.float32), (EVT["NoticeWeeks"] > 0).astype(numpy.float32))
        EMSK, ZMSK = ((EVT["Zones"][:, None] & (numpy.uint32(1) << TZ[None, :])) != 0) & ((EVT["Services"][:, None] & (numpy.uint16(1) << IT["Service"][UI][None, :])) != 0), ((EVT["Zones"][:, None] >> numpy.arange(ENV.shape[0], dtype = EVT["Zones"].dtype)) & 1) > 0
        ZNE = self._RNG.standard_normal((NW, SZN.shape[0], len(C["Services"]["Priorities"])), dtype = numpy.float32)
        DSH = scipy.signal.lfilter(numpy.ones(1, dtype = numpy.float32), numpy.fromiter((1.0, -(DPHI := float(NSE["Demand"][1]))), dtype = numpy.float32, count = 2), (0.75 * ZNE + 0.25 * ZNE.mean(axis = 1, keepdims = True)) * (float(NSE["Demand"][0]) * numpy.sqrt(1.0 - DPHI ** 2)), axis = 0)
        EVL = scipy.sparse.csr_matrix(EH[:NW] * DMD * (0.25 + 0.75 * PLN[:NW]), dtype = numpy.float32) @ (EMF := EMSK.astype(numpy.float32))
        TRF, EVS = self._TF.Quantize(((DM := IT["Demand"][UI])[:, 0] + 0.7 * (DM[:, 1] - DM[:, 0])) * (1.0 + (DS := DSH[:, TZ, IT["Service"][UI]])) * (1.0 + Seasonality[:NW, TZ]) * numpy.exp(EVL), scipy.sparse.csr_matrix(EH * DMD * PLN, dtype = numpy.float32) @ EMF)
        del AGE, RCV, EH, ZNE, DSH, EMSK, EMF

        # -------- Simulation Tensors: Segment Tonnage, Gradient & Screening -------- #
        GRD = 1.0 + numpy.maximum(0.0, 150.0 / numpy.maximum(SI["RulingGradient"], 1.0) - 0.75)
        SL = (BS := (BC @ scipy.sparse.csr_matrix((numpy.ones((NP := (SIPI := SI["PI"]).size), dtype = numpy.float32), (numpy.arange(NP), SIPI)), shape = (NP, SI["Source"].size))).tocsr()).T @ (TRF * TFQ[None, :]).T
        AMGT = (SSM := SL.mean(axis = 1) * 1e-6) * 52.0
        SI |= self._TF.Quantize({"SSM": SSM, "SCTR": AMGT / (MNC[SI["Group"]] * numpy.maximum(SI["Line"], 1)), "SMGT": (SMGT := SSM[SIPI]), "SOH": (SOH := numpy.maximum(0.0, 1.0 - (AAMGT := SMGT * 52.0) / (MNCE := MNC[SI["Group"][SIPI]] * numpy.maximum(SI["Line"][SIPI], 1)))), "Screening": AAMGT / (350.0 * numpy.maximum(SI["Line"][SIPI], 1))})
        SI["BC"], SI["TF"], SOHS, SOHP, PGRD = self._TF.Quantize(BC, (BC @ numpy.column_stack((SI["Distance"][SIPI], SI["SpeedLimit"][SIPI], SI["Line"][SIPI], INS["Stations"]["LoopLines"][(STN := INS["Stations"]["Station"][SI["PS"]] if "Station" in INS["Stations"] else SCH["Station"][SI["PS"]])], SOH, WL[SIPT] > INS["Stations"]["EPL"][STN], AAMGT / MNCE))) / numpy.maximum(BC.sum(axis = 1)[:, None], 1.0), numpy.maximum(0.0, 1.0 - AMGT / (MNC[SI["Group"]] * numpy.maximum(SI["Line"], 1))), (BC @ SOH) / numpy.maximum(BC.sum(axis = 1), 1.0), (BC @ GRD[SIPI]) / numpy.maximum(BC.sum(axis = 1), 1.0))
        del SSM, SMGT, SOH, AMGT, AAMGT, MNCE, STN

        # -------- Simulation Tensors: Maintenance Hazard & Availability Ladder -------- #
        PE = numpy.maximum(numpy.column_stack(((E := INS["Engines"])["IA"], E["IB"], E["IC"], E["M12"], numpy.minimum(E["IOH"], E["IOHMD"] * 52.0 / numpy.maximum(E["REKM"], 1)), numpy.minimum(E["POH"], E["POHMD"] * 52.0 / numpy.maximum(E["REKM"], 1)))), 1.0)
        FK = numpy.column_stack(((FA := self._RNG.random(PE.shape[0], dtype = numpy.float32)) * PE[:, 3], FA * PE[:, 3], FA * PE[:, 3], FA * PE[:, 3], self._RNG.random(PE.shape[0], dtype = numpy.float32) * PE[:, 4], self._RNG.random(PE.shape[0], dtype = numpy.float32) * PE[:, 5]))
        HZ, LS, TW = numpy.zeros((PE.shape[0], NL), dtype = numpy.float32), numpy.zeros((PE.shape[0], NL), dtype = numpy.float32), numpy.arange(NL, dtype = numpy.float32)
        for (DN, WT), PK, FC in zip(C["Ladder"]["Engines"], PE.T, FK.T):
            HZ += WT * (PH := (TW + FC[:, None]) % PK[:, None]) / PK[:, None]
            numpy.maximum(LS, numpy.clip(DN - PH, 0.0, 1.0) + numpy.clip(PH + 1.0 - PK[:, None], 0.0, DN), out = LS)
        numpy.clip(1.0 - LS, 0.0, 1.0, out = LS)
        NEN = numpy.maximum(RC := numpy.bincount(TT := IT["Timetable"], weights = (M := (EI := IT["Engines"]) >= 0).sum(axis = 1), minlength = NTT).astype(numpy.intp), 1)
        HE, AV = ((SEL := scipy.sparse.csr_array((numpy.repeat(1.0 / NEN[TT], M.sum(axis = 1)), (numpy.repeat(TT, M.sum(axis = 1)), EI[M])), shape = (NTT, PE.shape[0]), dtype = numpy.float32)) @ (HZ + 1.0)).T.copy(), (SEL @ LS).T.copy()
        del HZ, LS, PE, FK, FA

        if (NO := numpy.flatnonzero(RC == 0)).size:
            PN = numpy.maximum((WCN := WC[NO, :WI.size]) @ numpy.column_stack((IW["SchA"][WI], IW["SchB"][WI], numpy.minimum(IW["IOH"][WI], IW["IOHMD"][WI] * 52.0 / numpy.maximum(IW["REKM"][WI], 1)), numpy.minimum(IW["POH"][WI], IW["POHMD"][WI] * 52.0 / numpy.maximum(IW["REKM"][WI], 1)))) / numpy.maximum(WCN.sum(axis = 1), 1)[:, None], 1.0)
            FKW, HZW, LSW = self._RNG.random(PN.shape, dtype = numpy.float32) * PN, numpy.zeros((PN.shape[0], NL), dtype = numpy.float32), numpy.zeros((PN.shape[0], NL), dtype = numpy.float32)
            for (DN, WT), PK, FC in zip(C["Ladder"]["Wagons"], PN.T, FKW.T):
                HZW += WT * (PH := (TW + FC[:, None]) % PK[:, None]) / PK[:, None]
                numpy.maximum(LSW, numpy.clip(DN - PH, 0.0, 1.0) + numpy.clip(PH + 1.0 - PK[:, None], 0.0, DN), out = LSW)
            HE[:, NO], AV[:, NO] = (1.0 + HZW).T, (1.0 - numpy.minimum(LSW, 1.0)).T
            del HZW, LSW, PN, FKW, WCN
        del TW; numpy.minimum(1.0, AV / 0.85, out = AV)
        EFR, ECLF = (SEL @ numpy.column_stack((E["FR"] * (1.0 + 0.5 * E["PLC"]), 52.0 / E["CL"] / E["REKM"]))).T; del SEL
        BHZ = HE * (((EFR * NEN / numpy.maximum(TFQ, 1)) * C["MTTR"][0] + (WC[:, :WI.size] @ (IW["FR"][WI] * (1.0 + 0.5 * (numpy.bincount(IW["Class"], weights = IW["PLC"]) / numpy.maximum(numpy.bincount(IW["Class"]), 1))[IW["Class"][WI]]))) * C["MTTR"][1]) / 78.0)[None, :]
        UFO = 0.5 * (1.0 - numpy.exp(-2.0 * BHZ[:NW] * (1.0 + 0.35 * (W0 := Weather[:, TZ, 0]) + 0.25 * (W1 := Weather[:, TZ, 1]) + 0.20 * (DMDR := TRF / DM[:, 1]))))
        WHZ = ((WRT := (BC @ SI["Distance"][SIPI]) * numpy.where(RC > 0, ECLF, (WC[:, :WI.size] @ (52.0 / IW["CL"][WI] / IW["REKM"][WI])) / numpy.maximum(WC[:, :WI.size].sum(axis = 1), 1)) * (0.7 + 0.3 * PGRD) * (1.0 + 0.20 * (1.0 - SOHP))) / numpy.maximum(WRT.max(), 1e-12))[None, :] * HE
        AR = (DMDR ** 1.35) * WHZ[:NW] * (1.0 + 0.25 * W1 + 0.15 * W0)
        del HE, WRT, NEN, RC, M, EI, E, EFR, ECLF, SOHP

        # -------- Simulation Tensors: Section & Platform Saturation, Cascade Delays (QD & DTN) -------- #
        (DMT := numpy.zeros((7, NTT), dtype = numpy.float32))[IT["Day"].astype(numpy.intp), TT] = 1.0
        SIG = numpy.where(SI["Signalling"] == numpy.searchsorted(self.Snapshot["Encodings"]["Segments"]["Signalling"]["Reverse"], "Automatic"), 1.65, 1.0)
        LCF = numpy.where(SI["Line"] <= 1, 0.85, 2.25 + 1.35 * numpy.log1p(numpy.maximum(SI["Line"] - 2, 0))).astype(numpy.float32)
        NRD = (DMT @ BS) / (864.0 * LCF * SIG); BS.data *= numpy.repeat(1.0 / numpy.maximum(BS.sum(axis = 1), 1.0), numpy.diff(BS.indptr))
        FOG = (FGL := numpy.clip((INS["Stations"]["Location"][SI["Source"], 0] - 21.0) / 8.0, 0.0, 1.2)[:, None]) * numpy.clip(0.55 - Weather[:, (ZSG := INS["Stations"]["Zone"][SI["Source"]]), 1].T, 0.0, 0.55)
        EMPE = 0.5 * (EVT["CautionSpeed"] > 0) * (100.0 / numpy.maximum(EVT["CautionSpeed"], 10.0) - 1.0) + EVT["BlockDuration"] / 112.0 + numpy.maximum(-EVT["Severity"], 0.0) * (1.0 - DMD)
        DZ = numpy.exp(scipy.signal.lfilter(numpy.ones(1, dtype = numpy.float32) * 0.45, numpy.fromiter((1.0, -0.55), dtype = numpy.float32, count = 2), (ECP[:NW] * EMPE * (0.25 + 0.75 * PLN[:NW])) @ ZMSK, axis = 0))
        MONV = Weather[:, ZSG, 0].T * (0.65 + 0.35 * GRD[:, None]) * (1.25 - 0.45 * SOHS[:, None]); MRP = SI["TravelTime"][SIPI] * 60.0
        RF = ((TTM := SI["TravelTime"][:, None] * 60.0) * (0.75 + 0.25 * GRD[:, None]) * (1.0 + 0.25 * Weather[:, ZSG, 0].T + 0.30 * FOG + 0.25 * (1.0 - SOHS[:, None]) + 0.15 * MONV) + 3.0) / DZ[:, ZSG].T
        DZS, SLK, MRN = DZ[:, INS["Stations"]["Zone"]].T, BC @ numpy.maximum((SCH["Arrival"][SI["PS"] + 1].astype(int) - SCH["Departure"][SI["PS"]]) - MRP, 0.0), BC @ MRP
        STT, STS, STP = numpy.repeat(numpy.arange(NTT), numpy.diff(SCH["Offsets"])), SCH["Station"].astype(numpy.intp), SCH["Platform"].astype(numpy.intp)
        DWL = numpy.clip(numpy.maximum(SCH["Departure"].astype(int) - SCH["Arrival"].astype(int), 0) + 3.0, 0.0, 1440.0)
        MXP = int(max(int(STP.max(initial = 1)), int(INS["Stations"]["Platforms"].max(initial = 1)))) + 1
        SPK, NSP = STS * MXP + STP.clip(0, MXP - 1), int(INS["Stations"]["Code"].size) * MXP
        PLCN = numpy.maximum(numpy.bincount(SPK, minlength = NSP), 1).astype(numpy.float32)
        NCPL = 864.0 * numpy.maximum(1.0 + 0.5 * (INS["Stations"]["LoopLines"][STS] / numpy.maximum(INS["Stations"]["Platforms"][STS], 1)), 1.0)
        SWI = scipy.sparse.csr_array((numpy.ones(STT.size, dtype = numpy.float32), (STT, numpy.arange(STT.size))), shape = (NTT, STT.size))
        QD, WS, WN = (numpy.zeros((NTT, NW), dtype = numpy.float32) for _ in range(3)); LDF = SL / numpy.maximum(SL.mean(axis = 1, keepdims = True), 1e-8)
        PMX = (1.0 + 0.20 * (1.0 - PR / max(float(PR.max()), 1.0))) * (1.0 + 0.12 * numpy.minimum(TFQ / 12.0, 2.0))
        for D in range(7):
            (RHD := RF * NRD[D][:, None] * LDF).clip(0.0, 0.9, out = RHD); numpy.divide(RHD, QDD := 1.0 - RHD, out = QDD); R = numpy.flatnonzero(DMT[D] > 0)
            QD[R] += (BR := BS[R]) @ QDD; WS[R] += BR @ (QDD * (TTM + 3.0))
            WD = DMT[D][STT]
            POW = numpy.clip(numpy.bincount(SPK, weights = WD * DWL, minlength = NSP), 0.0, 1440.0 * max(MXP, 1))
            PCN = numpy.clip(numpy.bincount(SPK, weights = WD, minlength = NSP), 0.0, 1440.0)
            PRNT = numpy.clip((POW[SPK][:, None] / numpy.maximum(NCPL[:, None] * numpy.maximum(DZS[STS], 0.1), 1e-6)), 0.0, 0.9)
            WN[R] += SWI[R] @ ((PRNT / (1.0 - PRNT)) * (POW[SPK] / numpy.maximum(PCN[SPK], 1.0))[:, None] / numpy.sqrt(PLCN[SPK])[:, None])
        QD = (QD / numpy.maximum(TFQ[:, None], 1.0)) * PMX[:, None]; WS *= ((BC.sum(axis = 1) / numpy.maximum(TFQ, 1.0)) * PMX)[:, None]; WN /= numpy.maximum(TFQ[:, None], 1.0)
        WN[1:] += 0.20 * WN[:-1]; QD[1:] += 0.15 * QD[:-1]
        PRN, PDZ, PFG = (BS @ Weather[:, ZSG, 0].T).T, -(BS @ numpy.log(DZ[:, ZSG].T)).T, (BS @ FOG).T
        PBL = (BS @ (ECP * EMPE * PLN @ ZMSK)[:, ZSG].T).T
        SWR, SWF = (BS @ SRCL[:, ZSG].T).T, (BS @ (FGL * numpy.clip(0.55 - STCL[:, ZSG].T, 0.0, 0.55))).T
        del Weather, SRCL, STCL, FGL, RF, DZ, DZS, LDF, DMT, SL, NRD, LCF, MONV, TTM, DMD, PLN, ECP, EMPE, ZMSK, FOG, GRD, PMX, STT, STS, STP, DWL, MXP, SPK, NSP, PLCN, NCPL, SWI, POW, PCN, PRNT  # pyright: ignore[reportPossiblyUnboundVariable]
        QD = QD.T; WS += WN; del WN
        QDN = numpy.minimum(QD / numpy.maximum(QD[:TC].max(), 1e-8), 1.25); NAV = AV[:NW] * (1.0 - UFO)
        WS += ((15.0 + numpy.minimum(numpy.bincount(TT, weights = IT["Delay"], minlength = NTT) / numpy.maximum(TFQ, 1.0), 120.0))[:, None] * (0.48 + 0.50 * PRN.T + 0.40 * PFG.T + 0.65 * (1.0 - NAV.T) + numpy.minimum(PDZ.T, 1.5) + 0.22 * QDN.T * (1.10 - NAV.T)))
        DTN = WS.T.copy(); VB = (WS * ((VK := (0.1 + PR / max(float(PR.max()), 1.0)) * (1.0 - SLK / (RTS := numpy.maximum(SLK + MRN, 1.0))) / RTS) / VK.max())[:, None]).T; del WS, MRP, VK, RTS, ZSG, QDN
        VBN = numpy.minimum(VB / numpy.maximum(VB[:TC].max(), 1e-8), 1.0)
        NAV[1:] *= (1.0 - 0.06 * VBN[:-1]); NAV[2:] *= (1.0 - 0.025 * VBN[:-2]); del VBN
        for X in (QD, AR, VB, DTN, UFO): X /= numpy.maximum(X[:TC].max(), 1e-8)
        SDEG = numpy.maximum(numpy.asarray(BS.sum(axis = 0)).ravel(), 1.0)
        QDC, DTC = (BS @ ((BS.T @ QD.T) / SDEG[:, None])).T, (BS @ ((BS.T @ DTN.T) / SDEG[:, None])).T
        QDC /= numpy.maximum(QDC[:TC].max(), 1e-8); DTC /= numpy.maximum(DTC[:TC].max(), 1e-8)

        CTX = numpy.column_stack((PR / max(float(PR.max()), 1.0), TFQ / 7.0, IT["Service"][UI] / max(float(IT["Service"].max()), 1.0), (DIST := BC @ SI["Distance"][SIPI]) / max(float(DIST.max()), 1e-8), SLK / numpy.maximum(SLK + MRN, 1.0), BS @ SIG, BS @ SI["Line"].astype(numpy.float32), BS @ SOHS, numpy.minimum(numpy.bincount(TT, weights = IT["Delay"], minlength = NTT) / numpy.maximum(TFQ, 1.0), 120.0) / 120.0, (STPD := (STPC := BC.sum(axis = 1)) / numpy.maximum(DIST, 1.0)) / max(float(STPD.max()), 1e-8), (BC @ (INS["Stations"]["LoopLines"][SCH["Station"][SI["PS"]]] / numpy.maximum(INS["Stations"]["Platforms"][SCH["Station"][SI["PS"]]], 1))) / numpy.maximum(STPC, 1.0), PGRD)).astype(numpy.float32)
        CTX = (CTX - CTX.mean(axis = 0)) / numpy.maximum(CTX.std(axis = 0), 1e-8)
        self._Snapshot["Tensors"]["CTX"] = self._TF.Quantize(CTX); del CTX, DIST, SLK, MRN, SIG, SOHS, BS, SDEG, STPD, STPC, PGRD

        # -------- Simulation Tensors: Targets (4 Targets: Attrition, Detention, Saturation, Utilization) -------- #
        Targets = numpy.empty((NW, NTT, 4), dtype = numpy.float32)
        Targets[..., 0] = 0.5 * (UFO + AR)
        Targets[..., 1] = DTN
        Targets[..., 2] = QD
        Targets[..., 3] = DMDR
        numpy.minimum(Targets, Targets[:TC].mean(axis = (0, 1), keepdims = True) + 3.0 * Targets[:TC].std(axis = (0, 1), keepdims = True), out = Targets)
        Targets -= (TM := Targets[:TC].mean(axis = (0, 1), keepdims = True)); Targets /= (TS := numpy.maximum(Targets[:TC].std(axis = (0, 1), keepdims = True), 1e-8))
        self._Snapshot["Tensors"]["Targets"], self._Snapshot["Tensors"]["Normalizations"] = self._TF.Quantize(Targets), {"Targets": (self._TF.Quantize(TM), self._TF.Quantize(TS))}
        TSZ = Targets.shape; del Targets, TM, TS

        # -------- Simulation Tensors: Features (34 Channels: 4 Target Histories + 10 Causal + 20 Pre-Scheduled/Seasonal Leads) -------- #
        K1, K2, K3, K4 = min(1, HH), min(2, HH), min(3, HH), min(4, HH)
        Features = numpy.empty((NW, NTT, 34), dtype = numpy.float32)
        Features[..., 0]  = 0.5 * (UFO + AR)
        Features[..., 1]  = DTN
        Features[..., 2]  = QD
        Features[..., 3]  = DMDR
        Features[..., 4]  = NAV
        Features[..., 5]  = VB
        Features[..., 6]  = QDC
        Features[..., 7]  = DTC
        Features[..., 8]  = PFG
        Features[..., 9]  = PRN
        Features[..., 10] = W1
        Features[..., 11] = DS
        Features[..., 12] = EVL
        Features[..., 13] = PDZ
        Features[..., 14] = Seasonality[K1:K1 + NW, TZ]
        Features[..., 15] = Seasonality[K4:K4 + NW, TZ]
        Features[..., 16] = SWR[K2:K2 + NW]
        Features[..., 17] = SWF[K2:K2 + NW]
        Features[..., 18] = EVS[K1:K1 + NW]
        Features[..., 19] = EVS[K2:K2 + NW]
        Features[..., 20] = EVS[K3:K3 + NW]
        Features[..., 21] = EVS[K4:K4 + NW]
        Features[..., 22] = PBL[K1:K1 + NW]
        Features[..., 23] = PBL[K2:K2 + NW]
        Features[..., 24] = PBL[K3:K3 + NW]
        Features[..., 25] = PBL[K4:K4 + NW]
        Features[..., 26] = WHZ[K1:K1 + NW]
        Features[..., 27] = WHZ[K2:K2 + NW]
        Features[..., 28] = WHZ[K3:K3 + NW]
        Features[..., 29] = WHZ[K4:K4 + NW]
        Features[..., 30] = BHZ[K1:K1 + NW]
        Features[..., 31] = BHZ[K2:K2 + NW]
        Features[..., 32] = BHZ[K3:K3 + NW]
        Features[..., 33] = BHZ[K4:K4 + NW]
        del DMDR, AR, QD, VB, DTN, UFO, AV, NAV, QDC, DTC, SWR, SWF, EVL, EVS, PDZ, PBL, DS, WHZ, BHZ, TRF, W0, W1, PFG, PRN, Seasonality, AW, T
        Features -= (FM := Features[:TC].mean(axis = (0, 1), keepdims = True)); Features /= (FS := numpy.maximum(Features[:TC].std(axis = (0, 1), keepdims = True), 1e-8))
        self._Snapshot["Tensors"]["Features"], self._Snapshot["Tensors"]["Normalizations"]["Features"] = self._TF.Quantize(Features), (self._TF.Quantize(FM), self._TF.Quantize(FS))
        FSZ = Features.shape; del Features, FM, FS
        self._Log.Metrics("Tensors: Features: %s | Targets: %s | Tensor Memory: [%s] | Total Memory: [%s] | Tensor Time: [%s] | Total Time: [%s]", FSZ, TSZ, self._M.Split(), self._M.Total(), self._T.Split(), self._T.Elapsed())

# -------- Analytics Engine -------- #
class AnalyticsEngine:
    __slots__ = ("_Log", "_T", "_M", "_TF", "_Snapshot", "_Framework", "_Device", "_Provider", "_TDevice", "_Models", "_Targets", "_Features", "_CTX", "_Evaluations", "_Weights", "_Predictions", "_Encodings")
    def __init__(self, Snapshot, Framework, Device, Provider, TorchDevice):
        self._Log, self._T, self._M, self._Snapshot, self._Framework, self._Models, self._Evaluations, self._Weights, self._Predictions = Logger("Analytics", "ML"), Timer(), Memory(), Snapshot, Framework, {}, {}, {}, {}
        self._Device, self._Provider, self._TDevice, self._Targets, self._Features, self._CTX, self._Encodings = Device, Provider, TorchDevice, (TNS := self._Snapshot["Tensors"])["Targets"], TNS["Features"], TNS["CTX"], self._Snapshot["Encodings"]; self._TF = Transforms(Device = self._TDevice)
        logging.getLogger("torch").setLevel(logging.ERROR); logging.getLogger("torch.onnx").setLevel(logging.ERROR)

    # -------- Train -------- #
    def Train(self):
        self._Models["TCNN"] = TCNN(self._TDevice, self._TF, (C := Configuration["Analytics"])["Lookback"] * self._Features.shape[-1], C["Horizon"] * self._Targets.shape[-1], self._CTX.shape[-1])
        self._Log.Metrics("Training Started: Features: %s | Targets: %s", self._Features.shape, self._Targets.shape)

        self._Models["TCNN"].Fit(self._Features[:(TC := int(self._Features.shape[0] * C["Split"]))], self._Targets[:TC], self._CTX); self._Weights["TCNN"] = self._Models["TCNN"].state_dict()
        self._Log.Metrics("TCNN Trained: Memory: [%s] | Time: [%s]", self._M.Split(), self._T.Split())

        # -------- Hardware ONNX Compilation -------- #
        for N in ("torch.onnx", "onnxscript"): (L := logging.getLogger(N)).setLevel(logging.ERROR); L.propagate = False
        torch.onnx.export((M := self._Models["TCNN"]).cpu().eval(), (torch.randn(C["SessionChunk"], M._R[0], M._R[1]), torch.randn(C["SessionChunk"], self._CTX.shape[-1])), (BFR := io.BytesIO()), opset_version=18)  # type: ignore[reportArgumentType]
        self._Weights["ONNX"] = BFR.getvalue(); M.to(self._TDevice)
        self._Log.Metrics("Inference Compiled: Memory: [%s] | Total Memory: [%s] | Time: [%s] | Total Time: [%s]", self._M.Split(), self._M.Total(), self._T.Split(), self._T.Elapsed())
        return {"Weights": self._Weights}

    # -------- Load -------- #
    def Load(self, CSnapshot):
        self._Models, self._Weights, self._Evaluations, self._Predictions = {"TCNN": TCNN(self._TDevice, self._TF, (C := Configuration["Analytics"])["Lookback"] * self._Features.shape[-1], C["Horizon"] * self._Targets.shape[-1], self._CTX.shape[-1])}, CSnapshot["Weights"], CSnapshot.get("Evaluations", {}), CSnapshot.get("Predictions", None)
        if "TCNN" in self._Weights: self._Models["TCNN"].load_state_dict(self._Weights["TCNN"])
        if "ONNX" not in self._Weights:
            for N in ("torch.onnx", "onnxscript"): (L := logging.getLogger(N)).setLevel(logging.ERROR); L.propagate = False
            torch.onnx.export((M := self._Models["TCNN"]).cpu().eval(), (torch.randn(C["SessionChunk"], M._R[0], M._R[1]), torch.randn(C["SessionChunk"], self._CTX.shape[-1])), (BFR := io.BytesIO()), opset_version=18); self._Weights["ONNX"] = BFR.getvalue(); M.to(self._TDevice)  # type: ignore[reportArgumentType]
        self._Models["ONNX"] = self._TF.Session(self._Weights["ONNX"], self._Framework, self._Device, self._Provider)  # type: ignore[reportArgumentType]
        self._Log.Metrics("Session Established: Memory: [%s] | Time: [%s]", self._M.Split(), self._T.Split())

        # -------- Model Evaluation -------- #
        if not self._Evaluations:
            TMASE, TCONC, TDISC, TWASS, TSENS = self._Models["TCNN"].Predict(self._Features[(TC := int(self._Features.shape[0] * C["Split"])):], self._Targets[TC:], self._CTX, self._Models["ONNX"]); TM, TS = self._Snapshot["Tensors"]["Normalizations"]["Targets"]; TS2 = TS.squeeze()
            FX, CX, BH, (NI, NC_IN) = numpy.ascontiguousarray(self._Features[-C["Lookback"]:].transpose(1, 2, 0), dtype=numpy.float32), numpy.ascontiguousarray(self._CTX, dtype=numpy.float32), C["SessionChunk"], (self._Models["ONNX"].get_inputs()[0].name, self._Models["ONNX"].get_inputs()[1].name)
            self._Predictions = numpy.empty((FX.shape[0], self._Models["TCNN"]._S.out_features), dtype=numpy.float32)
            for I in range(0, FX.shape[0], BH): self._Predictions[I:I + BH] = numpy.asarray(self._Models["ONNX"].run(None, {NI: numpy.pad(FX[I:I + CN], ((0, BH - CN), (0, 0), (0, 0)), mode="edge") if (CN := min(BH, FX.shape[0] - I)) < BH else FX[I:I + CN], NC_IN: numpy.pad(CX[I:I + CN], ((0, BH - CN), (0, 0)), mode="edge") if CN < BH else CX[I:I + CN]})[0])[:CN]
            self._Predictions = self._Predictions.reshape(FX.shape[0], len(C["Targets"]), C["Horizon"]).mean(axis=-1) * TS2 + TM.squeeze(); del FX, CX
            self._Evaluations = {"General": {"MASE": TMASE.mean().item(), "Concordance": TCONC.mean().item(), "Discrimination": TDISC.mean().item(), "Wasserstein": TWASS.mean().item(), "Sensitivity": TSENS.mean().item()}, "Targets": {N: {"MASE": TMASE[I].item(), "Concordance": TCONC[I].item(), "Discrimination": TDISC[I].item(), "Wasserstein": TWASS[I].item(), "Sensitivity": TSENS[I].item()} for I, N in enumerate(C["Targets"])}}
        self._Snapshot["Predictions"] = self._TF.Quantize(self._Predictions)
        self._Log.Metrics("Loaded Model Metrics | MASE: %s | Concordance: %s | Discrimination: %s | Wasserstein: %s | Sensitivity: %s", (G := self._Evaluations["General"])["MASE"], G["Concordance"], G["Discrimination"], G["Wasserstein"], G["Sensitivity"])
        for N, M in self._Evaluations["Targets"].items(): self._Log.Metrics("%s | MASE: %s | Concordance: %s | Discrimination: %s | Wasserstein: %s | Sensitivity: %s", N, M["MASE"], M["Concordance"], M["Discrimination"], M["Wasserstein"], M["Sensitivity"])
        return {"Evaluations": self._Evaluations, "Predictions": self._Predictions, "Weights": self._Weights}

# -------- Adjudicator -------- #
class Adjudicator:
    __slots__ = ("_Log", "_T", "_M", "_TF", "_Snapshot", "_Evaluations", "_Predictions", "_Manifest")
    def __init__(self, Snapshot, Evaluations, Predictions):
        self._Log, self._T, self._M, self._TF, self._Snapshot, self._Evaluations, self._Predictions, self._Manifest = Logger("Adjudicator", "ML"), Timer(), Memory(), Transforms(), Snapshot, Evaluations, Predictions[Snapshot["Instances"]["Trains"]["Timetable"]], {}
        self.Adjudicate()

# -------- Adjudicate -------- #
    def Adjudicate(self):
        self._Log.Metrics("Instances: Engines: %s | Wagons: %s | Trains: %s | Segments: %s | Stations: %s | Schedules: %s | Events: %s | Graph Nodes: %s", (E := (INS := self._Snapshot["Instances"])["Engines"])["Class"].size, (W := INS["Wagons"])["Class"].size, (TRN := INS["Trains"])["Type"].size, (SI := INS["Segments"])["Source"].size, (STN := INS["Stations"])["Code"].size, (SCH := INS["Schedules"])["Offsets"].size - 1, INS["Events"]["Name"].size, (ADJ := INS["Graph"]["Adjacency"]).shape[0])
        ATT, DET, SAT, UTL, TDIST = self._Predictions[:, 0], self._Predictions[:, 1], self._Predictions[:, 2], self._Predictions[:, 3], (SI["BC"] @ SI["Distance"][SI["PI"]])[TRN["Timetable"]]
        TM, TS = (NRM := self._Snapshot["Tensors"]["Normalizations"]["Targets"])[0].mean(axis=0), NRM[1].ravel()
        SM, AM, DM, META, DRVM, NS = TM + 1.0 * TS, TM + 1.4 * TS, TM + 2.1 * TS, {}, numpy.array(Configuration["Adjudicator"]["Drivers"]), numpy.uint32(STN["Code"].size)

        # -------- A1 [Scheduled / Immediate Withdrawal — RDSO Codal Life & Repeat-Failure Standard] -------- #
        PLC, FOR, CLS = numpy.concatenate([E["PLC"], W["PLC"]]), numpy.concatenate([E["FOR"], W["FOR"]]), numpy.concatenate([E["Class"], W["Class"] + E["Class"].max() + 1])
        IMM = (PLC >= 1.00) | ((PLC >= 0.95) & (FOR >= 3) & ((RT := FOR / numpy.maximum(PLC * numpy.concatenate([E["CL"], W["CL"]]) / 52.0, 1.0)) > 2.5 * (CRT := (numpy.bincount(CLS, weights=RT) / numpy.maximum(numpy.bincount(CLS), 1))[CLS])))
        EATT = numpy.zeros(PLC.size, dtype=numpy.float32); numpy.maximum.at(EATT, (TEN := TRN["Engines"][:, 0])[TM_E := TEN >= 0], ATT[TM_E])
        if (Q := numpy.flatnonzero(IMM | (PLC >= 0.96) | ((PLC >= 0.85) & (FOR >= 3) & (RT > 2.5 * CRT)) | numpy.isin(numpy.arange(PLC.size), TEN[ATT > DM[0]]))).size and (POOL := numpy.flatnonzero(~numpy.isin(numpy.arange(PLC.size), Q))).size:
            Q, PSRT = Q[numpy.argsort(-(IMP1 := numpy.concatenate([E["HaulageTariff"][:, 1] * E["REKM"], W["HaulageTariff"][:, 1] * W["REKM"]]) / 52.0)[Q])], POOL[numpy.lexsort((PLC[POOL], CLS[POOL]))]
            self._Manifest["A1"] = {"ID": numpy.char.add("A1-", numpy.char.add(numpy.where(IE := Q < E["PLC"].size, "L", "W"), numpy.char.zfill(numpy.where(IE, IE.cumsum(), (~IE).cumsum()).astype(str), 4))), "Affected": (IDS := numpy.concatenate([E["RoadNumber"], W["WagonNumber"]]))[Q], "Recommendations": numpy.column_stack([IMM[Q].view(numpy.uint8), IDS[PSRT[numpy.searchsorted(CLS[PSRT], CLS[Q]).clip(0, PSRT.size - 1)]]])}
            META["A1"] = (numpy.maximum(PLC[Q] / 0.96, EATT[Q] / max(float(DM[0]), 1e-6)), numpy.where(IMM[Q], 2, 1).astype(numpy.uint8), numpy.where(IMM[Q] | (PLC[Q] >= 0.85), 4, 0).astype(numpy.uint8), IMP1[Q])
        self._Log.Metrics("A1: ScheduledWithdrawal: [E: %s | W: %s] | ImmediateWithdrawal: [E: %s | W: %s]", ((SW := ~IMM[Q]) & (IE := Q < E["PLC"].size)).sum(), (SW & ~IE).sum(), (~SW & IE).sum(), (~SW & ~IE).sum())

        # -------- A2 [Loco Link — RDSO Zero-Defect Priority Coaching Traction Standard] -------- #
        if (Q := numpy.flatnonzero((ATT > AM[0]) & (UTL > SM[3]) & (TRN["Priority"] <= 4) & (TEN >= 0))).size and (AE := numpy.flatnonzero((E["PLC"] < 0.55) & (E["FOR"] == 0))).size:
            Q, ESRT = (Q := Q[numpy.argsort(-(IMP2 := E["HaulageTariff"][TEN, 1] * TDIST)[Q])])[numpy.unique(TRN["TrainNo"][Q], return_index=True)[1]], AE[numpy.lexsort((E["PLC"][AE], E["Class"][AE]))]
            self._Manifest["A2"] = {"ID": numpy.char.add("A2-T", numpy.char.zfill(numpy.arange(1, Q.size + 1).astype(str), 4)), "Affected": TRN["TrainNo"][Q], "Recommendations": numpy.column_stack([numpy.broadcast_to(2, Q.size), E["RoadNumber"][ESRT[numpy.searchsorted(E["Class"][ESRT], E["Class"][TEN[Q]]).clip(0, ESRT.size - 1)]]])}
            META["A2"] = (ATT[Q] / max(float(AM[0]), 1e-6), numpy.full(Q.size, 1, dtype=numpy.uint8), numpy.zeros(Q.size, dtype=numpy.uint8), IMP2[Q])
        self._Log.Metrics("A2: LocoLink: %s", Q.size)

        # -------- A3 [Relief Staging — ART / ARME Critical Failure Readiness Standard] -------- #
        if (Q := numpy.flatnonzero((ATT > DM[0]) & ((SAT > AM[2]) | (DET > DM[1])))).size:
            Q = Q[numpy.unique(TRN["TrainNo"][Q], return_index=True)[1]]
            self._Manifest["A3"] = {"ID": numpy.char.add("A3-T", numpy.char.zfill(numpy.arange(1, Q.size + 1).astype(str), 4)), "Affected": TRN["TrainNo"][Q], "Recommendations": numpy.column_stack([numpy.broadcast_to(8, Q.size), SCH["Station"][SCH["Offsets"][:-1]][TRN["Timetable"][Q]]])}
            META["A3"] = (ATT[Q] / max(float(DM[0]), 1e-6), numpy.full(Q.size, 2, dtype=numpy.uint8), numpy.zeros(Q.size, dtype=numpy.uint8), TDIST[Q] * numpy.maximum(ATT[Q], 0.0))
        self._Log.Metrics("A3: ReliefStaging: %s", Q.size)

        # -------- N3 [Route Diversion — IRPWM USFD IMR Critical Rail Defect & Mean Corridor Saturation] -------- #
        CSAT = (numpy.bincount(SI["PI"], weights=SI["BC"].T @ (numpy.bincount(TRN["Timetable"], weights=SAT, minlength=SI["BC"].shape[0]) / numpy.maximum(numpy.bincount(TRN["Timetable"], minlength=SI["BC"].shape[0]), 1)), minlength=SI["Source"].size) / numpy.maximum(numpy.bincount(SI["PI"], weights=SI["BC"].T @ numpy.ones(SI["BC"].shape[0]), minlength=SI["Source"].size), 1))[SI["PI"]]
        DIVT = numpy.zeros(TRN["Type"].size, dtype=bool)
        if (Q := (FU := numpy.unique(SI["PI"], return_index=True)[1])[(SI["Screening"][FU] > 0.95) | (CSAT[FU] > DM[2])]).size and (Q := Q[numpy.unique(numpy.column_stack([numpy.minimum(SI["Source"][SI["PI"][Q]], SI["Destination"][SI["PI"][Q]]), numpy.maximum(SI["Source"][SI["PI"][Q]], SI["Destination"][SI["PI"][Q]])]), axis=0, return_index=True)[1]]).size:
            DIVT = ((SI["BC"] @ numpy.bincount(SI["PI"][Q], minlength=SI["BC"].shape[1])) > 0)[TRN["Timetable"]]
            self._Manifest["N3"] = {"ID": numpy.char.add("N3-S", numpy.char.zfill(numpy.arange(1, Q.size + 1).astype(str), 4)), "Affected": numpy.column_stack([SI["Source"][SI["PI"][Q]], SI["Destination"][SI["PI"][Q]]]), "Recommendations": numpy.column_stack([numpy.broadcast_to(5, Q.size), numpy.fromiter((ADJ.indices[ADJ.indptr[S] + numpy.argmin(SI["SCTR"][SI["SO"][numpy.searchsorted(SI["SK"], numpy.minimum(S, (NBRS := ADJ.indices[ADJ.indptr[S]:ADJ.indptr[S+1]])) * NS + numpy.maximum(S, NBRS))]])] for S in SI["Source"][SI["PI"][Q]]), dtype=int, count=Q.size)])}
            META["N3"] = (numpy.maximum(SI["Screening"][Q] / 0.95, CSAT[Q] / max(float(DM[2]), 1e-6)), numpy.full(Q.size, 2, dtype=numpy.uint8), numpy.where(SI["Screening"][Q] > 0.95, 5, 2).astype(numpy.uint8), SI["Distance"][SI["PI"][Q]] * numpy.maximum(CSAT[Q], 1.0))
        self._Log.Metrics("N3: RouteDiversion: %s", Q.size)

        # -------- N1 [Speed Restriction — IRPWM Track Fatigue & Capacity Caution Order] -------- #
        LPCUM = numpy.maximum.accumulate(numpy.where(numpy.isin(SCH["Station"], numpy.flatnonzero(STN["LoopLines"] > 0)), numpy.arange(SCH["Station"].size), 0))
        if (Q := (Q := numpy.flatnonzero(~DIVT & (((TTHP := SI["TF"][TRN["Timetable"], 6]) > 0.85) | ((SAT > DM[2]) & (ATT > SM[0])))))[numpy.unique(TRN["TrainNo"][Q], return_index=True)[1]]).size:
            self._Manifest["N1"] = {"ID": numpy.char.add("N1-T", numpy.char.zfill(numpy.arange(1, Q.size + 1).astype(str), 4)), "Affected": TRN["TrainNo"][Q], "Recommendations": numpy.column_stack([numpy.broadcast_to(3, Q.size), numpy.clip(SI["TF"][TRN["Timetable"][Q], 1] * (1.0 - 0.35 * numpy.maximum(TTHP[Q], numpy.maximum(SAT[Q] / max(float(DM[2]), 1e-6), ATT[Q] / max(float(DM[0]), 1e-6)))), 30.0, 75.0)])}
            META["N1"] = (numpy.maximum(TTHP[Q] / 0.85, SAT[Q] / max(float(DM[2]), 1e-6)), numpy.where(SAT[Q] > DM[2], 2, 1).astype(numpy.uint8), numpy.where(TTHP[Q] > 0.85, 5, 2).astype(numpy.uint8), TDIST[Q] * numpy.maximum(TTHP[Q], 0.5))
        self._Log.Metrics("N1: SpeedRestriction: %s", Q.size)

        # -------- N2 [Traffic Regulation — IR Block Working Freight Hold for Coaching Punctuality] -------- #
        if (Q := (Q := numpy.flatnonzero(~DIVT & (SAT > AM[2]) & (DET > AM[1]) & (TRN["Priority"] >= 5)))[numpy.unique(TRN["TrainNo"][Q], return_index=True)[1]]).size:
            self._Manifest["N2"] = {"ID": numpy.char.add("N2-T", numpy.char.zfill(numpy.arange(1, Q.size + 1).astype(str), 4)), "Affected": TRN["TrainNo"][Q], "Recommendations": numpy.column_stack([numpy.broadcast_to(4, Q.size), SCH["Station"][SCH["Offsets"][:-1]][TRN["Timetable"][Q]]])}
            META["N2"] = (numpy.maximum(S2R := SAT[Q] / max(float(AM[2]), 1e-6), D2R := DET[Q] / max(float(AM[1]), 1e-6)), numpy.full(Q.size, 1, dtype=numpy.uint8), numpy.where(S2R >= D2R, 2, 1).astype(numpy.uint8), TDIST[Q] * numpy.maximum(DET[Q], 0.0))
        self._Log.Metrics("N2: TrafficRegulation: %s", Q.size)

        # -------- S1 [Crossing Priority — IR GR 4.02 Precedence at Loop Stations] -------- #
        PTIDX, Q = numpy.searchsorted(SCH["Offsets"][1:], (SIDX := numpy.lexsort((SCH["Arrival"], SCH["Station"]))), side="right"), numpy.empty(0, dtype=numpy.intp)
        if (CM := (numpy.diff(SCH["Station"][SIDX]) == 0) & (SCH["Arrival"][SIDX][1:] < SCH["Departure"][SIDX][:-1])).any():
            PA, PB = PTIDX[:-1][CM], PTIDX[1:][CM]; LO = numpy.where((PRI := TRN["Priority"][(FR := numpy.searchsorted(TRN["Timetable"], numpy.arange(SCH["Offsets"].size - 1)))] * (1.0 + numpy.maximum(DET[FR], 0.0)) / (1.0 + numpy.maximum(SAT[FR], 0.0)))[PA] > PRI[PB], PA, PB); HI = numpy.where(LO == PA, PB, PA)
            if (VG := (DET[FR[HI]] > AM[1]) | (SAT[FR[HI]] > AM[2])).any():
                LO, HOLD, HI = LO[VG], numpy.where(STN["LoopLines"][SCH["Station"][SIDX][1:][CM][VG]] > 0, SCH["Station"][SIDX][1:][CM][VG], SCH["Station"][LPCUM[SCH["Offsets"][1:][LO[VG]] - 1]]), HI[VG]; LSRT = numpy.argsort(LO); LO, HOLD, HI = LO[LSRT], HOLD[LSRT], HI[LSRT]
                if (Q := numpy.unique(LO)).size:
                    UIDX = numpy.searchsorted(LO, Q)
                    self._Manifest["S1"] = {"ID": numpy.char.add("S1-T", numpy.char.zfill(numpy.arange(1, Q.size + 1).astype(str), 4)), "Affected": TRN["TrainNo"][FR[Q]], "Recommendations": numpy.column_stack([numpy.broadcast_to(6, Q.size), HOLD[UIDX]])}
                    META["S1"] = (numpy.maximum(S1D := DET[FR[HI[UIDX]]] / max(float(AM[1]), 1e-6), S1S := SAT[FR[HI[UIDX]]] / max(float(AM[2]), 1e-6)), numpy.full(Q.size, 1, dtype=numpy.uint8), numpy.where(S1D >= S1S, 1, 2).astype(numpy.uint8), TDIST[FR[HI[UIDX]]] * numpy.maximum(DET[FR[HI[UIDX]]], 0.0))
        self._Log.Metrics("S1: CrossingPriority: %s", Q.size)

        # -------- S2 [Rake Augmentation — IR Coaching (24-Coach / EPL) & Freight (58-Wagon) Load Factor Link] -------- #
        CUR, EPL = TRN["WagonComposition"][:TRN["Type"].size].sum(axis=1).ravel(), (numpy.maximum(12, numpy.minimum.reduceat((STN["EPL"][SCH["Station"]] // 24).clip(12, 24), SCH["Offsets"][:-1]))[TRN["Timetable"]] if "EPL" in STN else 24)
        RMAX, RMIN = numpy.where(IFR := numpy.char.startswith(self._Snapshot["Encodings"]["Configuration"]["ServiceNames"]["Reverse"], "Freight")[TRN["Service"]], 58, EPL), numpy.where(IFR, 30, 12)
        if (Q := (Q := numpy.flatnonzero((DELTA := numpy.where(UTL > 0.92, numpy.minimum(RMAX, CUR + numpy.ceil((UTL - 0.92) * CUR)), numpy.where((UTL < 0.35) & (CUR > RMIN), numpy.maximum(RMIN, CUR - numpy.ceil((0.35 - UTL) * CUR)), CUR)) - CUR) != 0))[numpy.unique(TRN["TrainNo"][Q], return_index=True)[1]]).size:
            WCS = TRN["WagonComposition"][Q].tocsr()
            Q, WDOM = Q[(ORD := numpy.argsort(-(IMP2S := numpy.abs(DELTA[Q]) * TDIST[Q] * (numpy.bincount(W["Class"], weights=W["HaulageTariff"][:, 1]) / numpy.maximum(numpy.bincount(W["Class"]), 1))[(WDOM := numpy.fromiter((WCS.indices[WCS.indptr[I]:WCS.indptr[I+1]][WCS.data[WCS.indptr[I]:WCS.indptr[I+1]].argmax()] for I in range(Q.size)), dtype=int, count=Q.size))])))], WDOM[ORD]
            self._Manifest["S2"] = {"ID": numpy.char.add("S2-T", numpy.char.zfill(numpy.arange(1, Q.size + 1).astype(str), 4)), "Affected": TRN["TrainNo"][Q], "Recommendations": numpy.column_stack([numpy.broadcast_to(7, Q.size), DELTA[Q], WDOM])}
            META["S2"] = (numpy.where(UTL[Q] > 0.92, UTL[Q] / 0.92, 0.35 / numpy.maximum(UTL[Q], 1e-3)), numpy.full(Q.size, 0, dtype=numpy.uint8), numpy.full(Q.size, 3, dtype=numpy.uint8), IMP2S[ORD])
        self._Log.Metrics("S2: RakeAugmentation: %s | Attach: %s | Detach: %s", Q.size, (DELTA[Q] > 0).sum(), (DELTA[Q] < 0).sum())

        # -------- S3 [Recovery Allowance — IR Working Time Table Engineering/Traffic Slack] -------- #
        if (Q := numpy.flatnonzero(~DIVT & (DET > DM[1]) & ~numpy.isin(TRN["TrainNo"], self._Manifest.get("S1", {}).get("Affected", ())))).size:
            Q = Q[numpy.unique(TRN["TrainNo"][Q], return_index=True)[1]]
            self._Manifest["S3"] = {"ID": numpy.char.add("S3-T", numpy.char.zfill(numpy.arange(1, Q.size + 1).astype(str), 4)), "Affected": TRN["TrainNo"][Q], "Recommendations": numpy.column_stack([numpy.broadcast_to(9, Q.size), numpy.clip(numpy.round(DET[Q] / max(float(DM[1]), 1e-6) * 10.0), 5.0, 20.0)])}
            META["S3"] = (DET[Q] / max(float(DM[1]), 1e-6), numpy.full(Q.size, 2, dtype=numpy.uint8), numpy.ones(Q.size, dtype=numpy.uint8), TDIST[Q] * numpy.maximum(DET[Q], 0.0))
        self._Log.Metrics("S3: RecoveryAllowance: %s", Q.size)

        # -------- S4 [Crew Staging — IR HOER 9-Hour Duty Notice / 10-Hour Running Limit] -------- #
        CRWCUM, DUTY = numpy.maximum.accumulate(numpy.where(numpy.isin(SCH["Station"], numpy.flatnonzero(STN["Category"] >= 3)), numpy.arange(SCH["Station"].size), 0)), ((SCH["Arrival"][SCH["Offsets"][1:] - 1] - SCH["Departure"][SCH["Offsets"][:-1]]) % 1440)[TRN["Timetable"]] + SI["TF"][TRN["Timetable"], 0] * DET
        if (Q := numpy.flatnonzero((DET > SM[1]) & (DUTY >= 540.0))).size:
            Q = Q[numpy.unique(TRN["TrainNo"][Q], return_index=True)[1]]
            self._Manifest["S4"] = {"ID": numpy.char.add("S4-T", numpy.char.zfill(numpy.arange(1, Q.size + 1).astype(str), 4)), "Affected": TRN["TrainNo"][Q], "Recommendations": numpy.column_stack([numpy.broadcast_to(10, Q.size), SCH["Station"][CRWCUM[SCH["Offsets"][1:][TRN["Timetable"][Q]] - 1]]])}
            META["S4"] = (numpy.maximum(S4D := DET[Q] / max(float(SM[1]), 1e-6), S4H := DUTY[Q] / 540.0), numpy.full(Q.size, 0, dtype=numpy.uint8), numpy.where(S4H >= S4D, 5, 1).astype(numpy.uint8), DUTY[Q] * numpy.maximum(DET[Q], 0.0))
        self._Log.Metrics("S4: CrewStaging: %s", Q.size)

        # -------- Manifest Resolution -------- #
        ZR, DR, SCR, ENR, ACT = (ENC := self._Snapshot["Encodings"])["Stations"]["Zone"]["Reverse"], ENC["Stations"]["Division"]["Reverse"], ENC["Stations"]["Code"]["Reverse"], ENC["Engines"]["RoadNumber"]["Reverse"], Configuration["Adjudicator"]["Actions"]
        for K, V in self._Manifest.items():
            SEV, BND, DRV, IMP = META[K]
            match K:
                case "A1": self._Manifest[K] = {"ID": V["ID"], "Entity": numpy.where(IL := numpy.char.startswith(V["ID"], "A1-L"), ENR[LAF := numpy.where(IL, AF := V["Affected"], 0)], (WNR := ENC["Wagons"]["WagonNumber"]["Reverse"])[WAF := numpy.where(~IL, AF, 0)]), "Action": numpy.where((RC := self._TF.Quantize(V["Recommendations"]))[:, 0] == 1, ACT[1], ACT[0]), "Target": numpy.where(IL, ENR[numpy.where(IL, RC[:, 1].astype(numpy.intp), 0)], WNR[numpy.where(~IL, RC[:, 1].astype(numpy.intp), 0)]), "Zone": ZR[STN["Zone"][ST := numpy.where(IL, E["Shed"][LIX := ENC["Engines"]["RoadNumber"]["Position"][LAF]], W["Depot"][WIX := ENC["Wagons"]["WagonNumber"]["Position"][WAF]])]], "Division": DR[STN["Division"][ST]], "Details": numpy.where(IL, numpy.char.add("Class: ", numpy.char.add(ENC["Engines"]["Class"]["Reverse"][E["Class"][LIX]], numpy.char.add(" | Shed: ", SCR[ST]))), numpy.char.add("Class: ", numpy.char.add(ENC["Wagons"]["Class"]["Reverse"][W["Class"][WIX]], numpy.char.add(" | Depot: ", SCR[ST]))))}
                case "N3": self._Manifest[K] = {"ID": V["ID"], "Entity": numpy.char.add(SCR[S0 := (AF := self._TF.Quantize(V["Affected"]))[:, 0].astype(numpy.intp)], numpy.char.add(" ↔ ", SCR[S1 := AF[:, 1].astype(numpy.intp)])), "Action": numpy.full(AF.shape[0], ACT[5]), "Target": numpy.char.add(SCR[S0], numpy.char.add(" ↔ ", numpy.char.add(SCR[(RC := self._TF.Quantize(V["Recommendations"]))[:, 1].astype(numpy.intp)], numpy.char.add(" ↔ ", SCR[S1])))), "Zone": ZR[STN["Zone"][S0]], "Division": DR[STN["Division"][S0]], "Details": numpy.char.add(ENC["Stations"]["Name"]["Reverse"][S0], numpy.char.add(" → ", ENC["Stations"]["Name"]["Reverse"][S1]))}
                case _:
                    match K:
                        case "A2": TRG = ENR[(RC := self._TF.Quantize(V["Recommendations"]))[:, 1].astype(numpy.intp)]
                        case "N1": TRG = numpy.char.add((RC := self._TF.Quantize(V["Recommendations"]))[:, 1].astype(int).astype(str), " km/h")
                        case "S2": TRG = numpy.char.add(numpy.where((RC := self._TF.Quantize(V["Recommendations"]))[:, 1] > 0, "+", ""), numpy.char.add(RC[:, 1].astype(int).astype(str), numpy.char.add(" × ", ENC["Wagons"]["Class"]["Reverse"][RC[:, 2].astype(numpy.intp)])))
                        case "S3": TRG = numpy.char.add((RC := self._TF.Quantize(V["Recommendations"]))[:, 1].astype(int).astype(str), " min")
                        case _: TRG = SCR[(RC := self._TF.Quantize(V["Recommendations"]))[:, 1].astype(numpy.intp)]
                    self._Manifest[K] = {"ID": V["ID"], "Entity": ENC["Trains"]["TrainNo"]["Reverse"][AF := V["Affected"]], "Action": numpy.full(AF.shape[0], ACT[int(RC[0, 0])]), "Target": TRG, "Zone": ZR[STN["Zone"][ST := SCH["Station"][SCH["Offsets"][:-1]][TRN["Timetable"][P := ENC["Trains"]["TrainNo"]["Position"][AF]]]]], "Division": DR[STN["Division"][ST]], "Details": numpy.char.add(ENC["Trains"]["Type"]["Reverse"][TRN["Type"][P]], numpy.char.add(" | ", ENC["Configuration"]["TrainServices"]["Reverse"][TRN["Service"][P]]))}
            self._Manifest[K] |= {"Severity": self._TF.Quantize(SEV), "Band": BND, "Driver": DRVM[DRV], "Impact": self._TF.Quantize(IMP)}
        del META

        self._Log.Metrics("Decisions: %s | Total: %s | Memory: [%s] | Time: [%s]", len(self._Manifest), sum(len(V["ID"]) for V in self._Manifest.values()), self._M.Total(), self._T.Elapsed())
        return self._Manifest

# -------- Dashboard -------- #
class Dashboard:
    __slots__ = ("_Log", "_Evaluations", "_Manifest", "_Application")
    def __init__(self, Evaluations, Manifest):
        self._Log, self._Manifest, self._Evaluations = Logger("Dashboard", "ML"), orjson.dumps({K: {FK: FV.tolist() for FK, FV in V.items()} for K, V in Manifest.items()}, option=orjson.OPT_SERIALIZE_NUMPY), orjson.dumps(Evaluations)
        self._Application = self._Build()

    def _Build(self):
        Application, C = FastAPI(), Configuration["Dashboard"]
        HTML = jinja2.Environment(loader=jinja2.BaseLoader()).from_string(C["HTML"]).render(CSS = C["CSS"],
            JS = jinja2.Environment(loader=jinja2.BaseLoader()).from_string(C["JS"]).render(MANIFEST = self._Manifest.decode(), EVALUATIONS = self._Evaluations.decode(), THRESHOLDS = orjson.dumps(C["Thresholds"]).decode(), ZONES = orjson.dumps(C["Zones"]).decode(), DIVISIONS = orjson.dumps(C["Divisions"]).decode()), MC = len(C["Thresholds"]), TC = len(Configuration["Analytics"]["Targets"]))
        Application.get("/")(lambda: HTMLResponse(HTML))
        Application.get("/Manifest")(lambda: Response(self._Manifest, media_type="application/json"))
        Application.get("/Evaluations")(lambda: Response(self._Evaluations, media_type="application/json"))
        return Application

    def Run(self, Host="127.0.0.1", Port=8080): self._Log.Metrics("Dashboard → http://%s:%d", Host, Port); uvicorn.run(self._Application, host=Host, port=Port, log_level="error")

# -------- Orchestrator -------- #
class ML:
    __slots__ = ("_Log", "_Framework", "_Device", "_Provider", "_TDevice", "_Snapshot", "_Analytics", "_Manifest")
    def __init__(self):
        self._Log = Logger("ML")

        # -------- Framework Resolution -------- #
        F = D = "cpu"
        for F0, D0 in Configuration["Analytics"]["Backends"]:
            try:
                match F0:
                    case "torch" if (M := __import__("torch")) and (M.backends.mps.is_available() if D0 == "mps" else M.cuda.is_available() if D0 in ("cuda", "hip", "rocm") else False): F, D = F0, D0; break
                    case "qnn" | "onnx" if Configuration["Analytics"]["Backends"][(F0, D0)] in __import__("onnxruntime").get_available_providers(): F, D = F0, D0; break
                    case "openvino" if any(D0.upper() in D1 for D1 in __import__("openvino").Core().available_devices): F, D = F0, D0; break
            except (ImportError, AttributeError, KeyError): continue

        # -------- Device Resolution -------- #
        try: TD = __import__("torch_directml").device()
        except ImportError: TD = M.device(D) if (F == "torch" and D in ("cuda", "hip", "rocm", "mps") and (M := __import__("torch"))) else (M.device("cuda") if (M := __import__("torch")).cuda.is_available() else M.device("cpu"))

        self._Framework, self._Device, self._Provider, self._TDevice = F, D, Configuration["Analytics"]["Backends"].get((F, D), F), TD
        self._Log.Metrics("Framework: [%s] | Device: [%s] | Provider: [%s] | Torch Device: [%s]", F, D, self._Provider, self._TDevice)

    # -------- Run -------- #
    def Run(self):
        with Database() as DB, Timer() as T:
            match DB.Reader("SimulationSnapshot"):
                case D if not D: self._Snapshot = SimulationEngine(Encodings = DB.Reader("Encodings"), Graph=DB.Reader("Graph"), **{TAB: DB.Reader(TAB) for TAB in Configuration["FS"]}).Snapshot; DB.Writer("SimulationSnapshot", self._Snapshot)
                case Data: self._Snapshot = Data
            self._Log.Metrics("Snapshot Dimensions: [%s] | DB Size: [%s] | Time: [%s]", Summary(self._Snapshot), DB.Size, T.Elapsed())

            # -------- Analytics & Models -------- #
            self._Analytics = AnalyticsEngine(self._Snapshot, self._Framework, self._Device, self._Provider, self._TDevice)
            match DB.Reader("Model"):
                case D if not D: DB.Writer("Model", W := self._Analytics.Train()); DB.Writer("Model", self._Analytics.Load(W))
                case Data: self._Analytics.Load(Data)

            # -------- Adjudication & Dashboard -------- #
            match DB.Reader("Decisions"):
                case D if not D: DB.Writer("Decisions", M := Adjudicator(self._Snapshot, self._Analytics._Evaluations, self._Analytics._Predictions)._Manifest); self._Manifest = M
                case Data: self._Manifest = Data
            _Dashboard = Dashboard(self._Analytics._Evaluations, self._Manifest).Run()
if __name__ == "__main__": ML().Run()

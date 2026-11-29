#include "sierrachart.h"

SCDLLName("VAP Multiplier Recommendation")

/*==========================================================================
  VAP MULTIPLIER RECOMMENDATION  -  Spec V1.1
  - Đếm MỌI nhóm giá VAP trong [Low, High] của mỗi nến (kể cả Ask = Bid = 0
    hoặc không có VAP record). Mỗi nhóm chỉ tính 1 lần.
  - Average Levels = (Sum Li) / N_valid, lấy trên N nến đã đóng gần nhất.
  - Gợi ý multiplier = round(Current * Avg / Midpoint), chặn min = 1.
  - CHỈ đề xuất, KHÔNG ghi vào Chart Settings (sc.VolumeAtPriceMultiplier chỉ đọc).
==========================================================================*/

// ---------------------------------------------------------------------------
// Helper: chia nguyên làm tròn xuống / lên (đúng cả với số âm)
// ---------------------------------------------------------------------------
static int FloorDivInt(int a, int b)
{
	int q = a / b;
	if ((a % b != 0) && ((a < 0) != (b < 0)))
		--q;
	return q;
}

static int CeilDivInt(int a, int b)
{
	return -FloorDivInt(-a, b);
}

// Chỉ số bucket VAP của một mức giá (đơn vị tick).
// Mode 0 (Round Up): theo ví dụ trong tài liệu Sierra Chart -
//   Tick Size = 1, Multiplier = 2: giá 101 và 102 cùng thuộc bucket 102.
// Mode 1 (Round Down): phương án dự phòng nếu căn bucket thực tế lệch 1 mức.
static int VAPBucketIndex(int PriceInTicks, int Multiplier, int AlignmentMode)
{
	if (AlignmentMode == 0)
		return CeilDivInt(PriceInTicks, Multiplier);

	return FloorDivInt(PriceInTicks, Multiplier);
}

enum VAPStatus
{
	VAP_STATUS_INSUFFICIENT = 0,
	VAP_STATUS_KEEP,
	VAP_STATUS_INCREASE,
	VAP_STATUS_DECREASE
};

// ---------------------------------------------------------------------------
SCSFExport scsf_VAPMultiplierRecommendation(SCStudyInterfaceRef sc)
{
	// Subgraph ẩn - chỉ để xem số liệu trong Data Window / dùng cho study khác
	SCSubgraphRef Subgraph_AvgLevels = sc.Subgraph[0];
	SCSubgraphRef Subgraph_Suggested = sc.Subgraph[1];
	SCSubgraphRef Subgraph_Current   = sc.Subgraph[2];

	SCInputRef Input_Lookback        = sc.Input[0];
	SCInputRef Input_TargetMin       = sc.Input[1];
	SCInputRef Input_TargetMax       = sc.Input[2];
	SCInputRef Input_MinValidBars    = sc.Input[3];
	SCInputRef Input_ShowCurrent     = sc.Input[4];
	SCInputRef Input_ShowAverage     = sc.Input[5];
	SCInputRef Input_ShowSuggested   = sc.Input[6];
	SCInputRef Input_ClosedBarOnly   = sc.Input[7];
	SCInputRef Input_Precision       = sc.Input[8];
	SCInputRef Input_Alignment       = sc.Input[9];
	SCInputRef Input_FontSize        = sc.Input[10];
	SCInputRef Input_HPos            = sc.Input[11];
	SCInputRef Input_VPos            = sc.Input[12];
	SCInputRef Input_ShowDebug       = sc.Input[13];

	if (sc.SetDefaults)
	{
		sc.GraphName = "VAP Multiplier Recommendation";
		sc.StudyDescription =
			"Đề xuất Volume at Price Multiplier dựa trên số nhóm giá VAP trung bình "
			"trong biên độ High-Low của N nến đã hoàn thành gần nhất. Chỉ đề xuất, "
			"không tự đổi setting.";

		sc.AutoLoop = 0;            // tự điều khiển vòng lặp
		sc.GraphRegion = 0;
		sc.ValueFormat = 1;
		sc.UpdateAlways = 0;

		Subgraph_AvgLevels.Name = "Average VAP Levels";
		Subgraph_AvgLevels.DrawStyle = DRAWSTYLE_HIDDEN;
		Subgraph_AvgLevels.PrimaryColor = RGB(255, 255, 255);

		Subgraph_Suggested.Name = "Suggested Multiplier";
		Subgraph_Suggested.DrawStyle = DRAWSTYLE_HIDDEN;
		Subgraph_Suggested.PrimaryColor = RGB(255, 255, 255);

		Subgraph_Current.Name = "Current Multiplier";
		Subgraph_Current.DrawStyle = DRAWSTYLE_HIDDEN;
		Subgraph_Current.PrimaryColor = RGB(255, 255, 255);

		Input_Lookback.Name = "Lookback Bars";
		Input_Lookback.SetInt(50);
		Input_Lookback.SetIntLimits(1, 5000);

		Input_TargetMin.Name = "Target Minimum Levels";
		Input_TargetMin.SetFloat(8.0f);
		Input_TargetMin.SetFloatLimits(1.0f, 1000.0f);

		Input_TargetMax.Name = "Target Maximum Levels";
		Input_TargetMax.SetFloat(16.0f);
		Input_TargetMax.SetFloatLimits(1.0f, 1000.0f);

		Input_MinValidBars.Name = "Minimum Valid Bars";
		Input_MinValidBars.SetInt(40);
		Input_MinValidBars.SetIntLimits(1, 5000);

		Input_ShowCurrent.Name = "Show Current Multiplier";
		Input_ShowCurrent.SetYesNo(1);

		Input_ShowAverage.Name = "Show Average VAP Levels";
		Input_ShowAverage.SetYesNo(1);

		Input_ShowSuggested.Name = "Show Suggested Multiplier";
		Input_ShowSuggested.SetYesNo(1);

		Input_ClosedBarOnly.Name = "Update on Closed Bar Only";
		Input_ClosedBarOnly.SetYesNo(1);

		Input_Precision.Name = "Display Precision (decimals)";
		Input_Precision.SetInt(1);
		Input_Precision.SetIntLimits(0, 3);

		Input_Alignment.Name = "VAP Bucket Alignment";
		Input_Alignment.SetCustomInputStrings("Round Up (theo tai lieu SC);Round Down");
		Input_Alignment.SetCustomInputIndex(0);

		Input_FontSize.Name = "Font Size";
		Input_FontSize.SetInt(10);
		Input_FontSize.SetIntLimits(6, 40);

		Input_HPos.Name = "Panel Horizontal Position (%)";
		Input_HPos.SetInt(1);
		Input_HPos.SetIntLimits(0, 100);

		Input_VPos.Name = "Panel Vertical Position (%)";
		Input_VPos.SetInt(95);
		Input_VPos.SetIntLimits(0, 100);

		Input_ShowDebug.Name = "Show Last Bar Levels (debug)";
		Input_ShowDebug.SetYesNo(0);

		return;
	}

	const int TextLineNumber = 58210000 + sc.StudyGraphInstanceID;

	if (sc.LastCallToFunction)
	{
		sc.DeleteACSChartDrawing(sc.ChartNumber, TOOL_DELETE_CHARTDRAWING, TextLineNumber);
		return;
	}

	if (sc.ArraySize < 2)
		return;

	const int LastIndex = sc.ArraySize - 1;

	// ---------------------------------------------------------------
	// 1. Đọc setting của chart
	// ---------------------------------------------------------------
	const int    CurrentMultiplier = (int)sc.VolumeAtPriceMultiplier;
	const double TickSize          = (double)sc.TickSize;
	const bool   SettingsOK        = (CurrentMultiplier >= 1 && TickSize > 0.0);
	const int    AlignmentMode     = Input_Alignment.GetIndex();

	// ---------------------------------------------------------------
	// 2. Xác định cửa sổ mẫu: N nến ĐÃ ĐÓNG gần nhất
	// ---------------------------------------------------------------
	int NewestIndex = LastIndex;
	if (Input_ClosedBarOnly.GetYesNo())
	{
		if (sc.GetBarHasClosedStatus(LastIndex) != BHCS_BAR_HAS_CLOSED)
			NewestIndex = LastIndex - 1;   // bỏ nến đang chạy
	}

	const int Lookback    = Input_Lookback.GetInt();
	const int OldestIndex = max(0, NewestIndex - Lookback + 1);
	const int MinValid    = min(Input_MinValidBars.GetInt(), Lookback);

	// ---------------------------------------------------------------
	// 3. Đếm số nhóm giá VAP trong [Low, High] của từng nến
	//    (KHÔNG lọc theo volume / VAP record)
	// ---------------------------------------------------------------
	int    ValidBars      = 0;
	double SumLevels      = 0.0;
	int    LastBarLevels  = 0;

	if (SettingsOK && NewestIndex >= OldestIndex)
	{
		for (int i = NewestIndex; i >= OldestIndex; --i)
		{
			const float High = sc.High[i];
			const float Low  = sc.Low[i];

			// High-Low không hợp lệ -> loại nến
			if (!(High >= Low) || (High == 0.0f && Low == 0.0f))
				continue;

			const int HighTicks = sc.PriceValueToTicks(High);
			const int LowTicks  = sc.PriceValueToTicks(Low);

			const int Levels =
				VAPBucketIndex(HighTicks, CurrentMultiplier, AlignmentMode)
				- VAPBucketIndex(LowTicks, CurrentMultiplier, AlignmentMode) + 1;

			if (Levels < 1)
				continue;

			SumLevels += Levels;
			++ValidBars;

			if (i == NewestIndex)
				LastBarLevels = Levels;
		}
	}

	// ---------------------------------------------------------------
	// 4. Quyết định
	// ---------------------------------------------------------------
	const double TargetMin = Input_TargetMin.GetFloat();
	const double TargetMax = Input_TargetMax.GetFloat();
	const double TargetMid = (TargetMin + TargetMax) * 0.5;

	VAPStatus Status = VAP_STATUS_INSUFFICIENT;
	double AvgLevels = 0.0;
	int SuggestedMultiplier = CurrentMultiplier;

	if (SettingsOK && ValidBars >= MinValid && ValidBars > 0 && TargetMid > 0.0)
	{
		AvgLevels = SumLevels / ValidBars;

		if (AvgLevels >= TargetMin && AvgLevels <= TargetMax)
		{
			Status = VAP_STATUS_KEEP;
		}
		else
		{
			// Multiplier đề xuất ≈ Current × (Avg / Midpoint), làm tròn gần nhất, min = 1
			int Estimate = (int)floor(CurrentMultiplier * (AvgLevels / TargetMid) + 0.5);
			if (Estimate < 1)
				Estimate = 1;

			if (AvgLevels > TargetMax)
			{
				// Tránh trường hợp làm tròn ra đúng bằng multiplier hiện tại
				if (Estimate <= CurrentMultiplier)
					Estimate = CurrentMultiplier + 1;

				Status = VAP_STATUS_INCREASE;
			}
			else
			{
				if (Estimate >= CurrentMultiplier)
					Estimate = max(1, CurrentMultiplier - 1);

				// Đã ở mức 1 thì không giảm thêm được nữa
				Status = (Estimate < CurrentMultiplier) ? VAP_STATUS_DECREASE : VAP_STATUS_KEEP;
			}

			SuggestedMultiplier = Estimate;
		}
	}

	// ---------------------------------------------------------------
	// 5. Ghi subgraph ẩn
	// ---------------------------------------------------------------
	Subgraph_AvgLevels[LastIndex] = (float)AvgLevels;
	Subgraph_Suggested[LastIndex] = (float)SuggestedMultiplier;
	Subgraph_Current[LastIndex]   = (float)CurrentMultiplier;

	// ---------------------------------------------------------------
	// 6. Bảng hiển thị trên chart
	// ---------------------------------------------------------------
	const int Precision = Input_Precision.GetInt();

	const char* StatusText = "Insufficient Data";
	COLORREF StatusColor   = RGB(160, 160, 160);

	switch (Status)
	{
	case VAP_STATUS_KEEP:     StatusText = "Keep Current";       StatusColor = RGB(80, 220, 120);  break;
	case VAP_STATUS_INCREASE: StatusText = "Increase Multiplier"; StatusColor = RGB(255, 170, 60);  break;
	case VAP_STATUS_DECREASE: StatusText = "Decrease Multiplier"; StatusColor = RGB(90, 180, 255);  break;
	default: break;
	}

	SCString Text;
	Text.Format("VAP MULTIPLIER RECOMMENDATION\n");

	if (!SettingsOK)
	{
		Text.AppendFormat("Cannot read Tick Size / VAP Multiplier\n");
	}
	else
	{
		if (Input_ShowCurrent.GetYesNo())
			Text.AppendFormat("Current VAP Multiplier : %d\n", CurrentMultiplier);

		Text.AppendFormat("Lookback               : %d bars (valid %d, min %d)\n",
			Lookback, ValidBars, MinValid);

		if (Status != VAP_STATUS_INSUFFICIENT)
		{
			if (Input_ShowAverage.GetYesNo())
				Text.AppendFormat("Average VAP Levels     : %.*f buckets/bar\n", Precision, AvgLevels);

			Text.AppendFormat("Target Range           : %g-%g buckets/bar\n", TargetMin, TargetMax);

			if (Input_ShowSuggested.GetYesNo())
				Text.AppendFormat("Suggested Multiplier   : %d\n", SuggestedMultiplier);
		}

		if (Input_ShowDebug.GetYesNo())
			Text.AppendFormat("Last bar levels (Li)   : %d\n", LastBarLevels);
	}

	Text.AppendFormat("Status                 : %s", StatusText);

	s_UseTool Tool;
	Tool.Clear();
	Tool.ChartNumber = sc.ChartNumber;
	Tool.DrawingType = DRAWING_TEXT;
	Tool.LineNumber  = TextLineNumber;
	Tool.AddMethod   = UTAM_ADD_OR_ADJUST;
	Tool.Region      = sc.GraphRegion;

	Tool.UseRelativeVerticalValues = 1;
	Tool.BeginDateTime = Input_HPos.GetInt();          // % theo chiều ngang
	Tool.BeginValue    = (float)Input_VPos.GetInt();   // % theo chiều dọc

	Tool.Text      = Text;
	Tool.Color     = StatusColor;
	Tool.FontFace  = "Consolas";
	Tool.FontSize  = Input_FontSize.GetInt();
	Tool.FontBold  = 1;
	Tool.FontBackColor = RGB(25, 25, 25);
	Tool.TransparentLabelBackground = 0;
	Tool.TextAlignment = DT_LEFT | DT_TOP;

	sc.UseTool(Tool);
}

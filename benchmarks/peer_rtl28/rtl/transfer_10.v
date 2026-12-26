module transfer_10 (
  input wire [7:0] local_caps,
  input wire [7:0] remote_caps,
  input wire [2:0] local_priority,
  input wire [2:0] remote_priority,
  input wire [1:0] override_mode,
  input wire prefer_quality,
  input wire force_fallback,
  output reg [7:0] enabled_features,
  output reg [7:0] rejected_local,
  output reg [7:0] rejected_remote,
  output reg [2:0] selected_format,
  output reg [2:0] selected_priority,
  output reg [2:0] rejection_reason,
  output reg [1:0] fallback_mode,
  output reg negotiation_ok,
  output reg quality_selected,
  output reg low_latency_selected,
  output reg override_applied
);
  localparam [1:0] OVR_NONE = 2'd0;
  localparam [1:0] OVR_LOCAL = 2'd1;
  localparam [1:0] OVR_REMOTE = 2'd2;
  localparam [1:0] OVR_BOTH = 2'd3;
  localparam [2:0] FMT_NONE = 3'd0;
  localparam [2:0] FMT_BASE = 3'd1;
  localparam [2:0] FMT_QUALITY = 3'd2;
  localparam [2:0] FMT_LOWLAT = 3'd3;
  localparam [2:0] FMT_BOTH = 3'd4;
  localparam [2:0] REJ_NONE = 3'd0;
  localparam [2:0] REJ_NO_COMMON = 3'd1;
  localparam [2:0] REJ_OVERRIDE = 3'd2;
  localparam [2:0] REJ_FORCED = 3'd3;
  localparam [1:0] FB_NONE = 2'd0;
  localparam [1:0] FB_BASE = 2'd1;
  localparam [1:0] FB_SAFE = 2'd2;
  localparam [1:0] FB_NEGOTIATE = 2'd3;
  reg [7:0] common_caps;
  reg [7:0] chosen_caps;
  reg [7:0] local_override_caps;
  reg [7:0] remote_override_caps;
  reg [7:0] effective_local;
  reg [7:0] effective_remote;
  reg [2:0] effective_priority;
  reg [2:0] candidate_format;
  reg [2:0] candidate_priority;
  reg candidate_ok;
  reg candidate_quality;
  reg candidate_lowlat;
  reg candidate_override;
  reg [2:0] candidate_reason;
  reg [1:0] candidate_fallback;
  always @* begin
    common_caps = local_caps & remote_caps;
    local_override_caps = local_caps;
    remote_override_caps = remote_caps;
    effective_local = local_caps;
    effective_remote = remote_caps;
    effective_priority = local_priority;
    override_applied = 1'b0;
    if (override_mode == OVR_LOCAL) begin
      effective_local = local_caps | 8'h01;
      local_override_caps = effective_local;
      override_applied = 1'b1;
    end else if (override_mode == OVR_REMOTE) begin
      effective_remote = remote_caps | 8'h01;
      remote_override_caps = effective_remote;
      override_applied = 1'b1;
    end else if (override_mode == OVR_BOTH) begin
      effective_local = local_caps | 8'h01;
      effective_remote = remote_caps | 8'h01;
      local_override_caps = effective_local;
      remote_override_caps = effective_remote;
      override_applied = 1'b1;
    end
    common_caps = effective_local & effective_remote;
    chosen_caps = common_caps;
    candidate_format = FMT_NONE;
    candidate_priority = 3'd0;
    candidate_ok = 1'b0;
    candidate_quality = 1'b0;
    candidate_lowlat = 1'b0;
    candidate_override = override_applied;
    candidate_reason = REJ_NONE;
    candidate_fallback = FB_NONE;
    if (force_fallback) begin
      chosen_caps = 8'h01;
      candidate_format = FMT_BASE;
      candidate_priority = 3'd0;
      candidate_ok = 1'b1;
      candidate_reason = REJ_FORCED;
      candidate_fallback = FB_SAFE;
    end else if (common_caps[0] == 1'b0) begin
      chosen_caps = 8'h00;
      candidate_format = FMT_NONE;
      candidate_priority = 3'd0;
      candidate_ok = 1'b0;
      candidate_reason = REJ_NO_COMMON;
      candidate_fallback = FB_NEGOTIATE;
    end else if (prefer_quality) begin
      if (common_caps[2] == 1'b1) begin
        chosen_caps = common_caps & 8'h04;
        candidate_format = FMT_QUALITY;
        candidate_priority = 3'd2;
        candidate_ok = 1'b1;
        candidate_quality = 1'b1;
      end else if (common_caps[1] == 1'b1) begin
        chosen_caps = common_caps & 8'h02;
        candidate_format = FMT_LOWLAT;
        candidate_priority = 3'd1;
        candidate_ok = 1'b1;
        candidate_lowlat = 1'b1;
      end else begin
        chosen_caps = common_caps & 8'h01;
        candidate_format = FMT_BASE;
        candidate_priority = 3'd0;
        candidate_ok = 1'b1;
        candidate_fallback = FB_BASE;
      end
    end else begin
      if (common_caps[1] == 1'b1) begin
        chosen_caps = common_caps & 8'h02;
        candidate_format = FMT_LOWLAT;
        candidate_priority = 3'd1;
        candidate_ok = 1'b1;
        candidate_lowlat = 1'b1;
      end else if (common_caps[2] == 1'b1) begin
        chosen_caps = common_caps & 8'h04;
        candidate_format = FMT_QUALITY;
        candidate_priority = 3'd2;
        candidate_ok = 1'b1;
        candidate_quality = 1'b1;
      end else begin
        chosen_caps = common_caps & 8'h01;
        candidate_format = FMT_BASE;
        candidate_priority = 3'd0;
        candidate_ok = 1'b1;
        candidate_fallback = FB_BASE;
      end
    end
    if (candidate_ok == 1'b1 && candidate_format == FMT_BASE && common_caps[2] == 1'b1 && common_caps[1] == 1'b1) begin
      candidate_format = FMT_BOTH;
      candidate_priority = 3'd2;
      candidate_quality = 1'b1;
      candidate_lowlat = 1'b1;
    end
    if (candidate_ok == 1'b1 && candidate_priority < effective_priority) begin
      candidate_priority = effective_priority;
    end
    if (candidate_ok == 1'b1 && candidate_priority < remote_priority) begin
      candidate_priority = remote_priority;
    end
    enabled_features = chosen_caps;
    rejected_local = local_override_caps & ~chosen_caps;
    rejected_remote = remote_override_caps & ~chosen_caps;
    selected_format = candidate_format;
    selected_priority = candidate_priority;
    rejection_reason = candidate_reason;
    fallback_mode = candidate_fallback;
    negotiation_ok = candidate_ok;
    quality_selected = candidate_quality;
    low_latency_selected = candidate_lowlat;
  end
endmodule

module transfer_16 (
  input  wire        clk,
  input  wire        rst,
  input  wire        cmd_valid,
  input  wire [1:0]  cmd_op,
  input  wire        cmd_ch,
  input  wire [7:0]  cmd_len,
  input  wire        done0,
  input  wire        done1,
  output reg         busy,
  output reg         dropped,
  output reg         complete,
  output reg         complete_ch,
  output reg  [7:0]  remaining0,
  output reg  [7:0]  remaining1,
  output reg  [7:0]  credits0,
  output reg  [7:0]  credits1,
  output reg  [1:0]  state0,
  output reg  [1:0]  state1
);
  localparam [1:0] OP_NOP     = 2'b00;
  localparam [1:0] OP_INC     = 2'b01;
  localparam [1:0] OP_LOAD    = 2'b10;
  localparam [1:0] OP_DISCARD = 2'b11;
  localparam [1:0] ST_IDLE    = 2'b00;
  localparam [1:0] ST_ACTIVE  = 2'b01;
  localparam [1:0] ST_DONE    = 2'b10;
  localparam [7:0] MAX_CREDIT = 8'd255;
  localparam [7:0] ZERO8      = 8'd0;
  localparam [7:0] ONE8       = 8'd1;

  reg        next_busy;
  reg        next_dropped;
  reg        next_complete;
  reg        next_complete_ch;
  reg [7:0]  next_remaining0;
  reg [7:0]  next_remaining1;
  reg [7:0]  next_credits0;
  reg [7:0]  next_credits1;
  reg [1:0]  next_state0;
  reg [1:0]  next_state1;
  reg        sel_done;
  reg [7:0]  sel_remaining;
  reg [7:0]  sel_credits;
  reg [1:0]  sel_state;
  reg        sel_active;

  always @* begin
    next_busy        = busy;
    next_dropped     = 1'b0;
    next_complete    = 1'b0;
    next_complete_ch = complete_ch;
    next_remaining0  = remaining0;
    next_remaining1  = remaining1;
    next_credits0    = credits0;
    next_credits1    = credits1;
    next_state0      = state0;
    next_state1      = state1;

    if (done0 && (state0 == ST_ACTIVE)) begin
      next_state0     = ST_DONE;
      next_complete   = 1'b1;
      next_complete_ch = 1'b0;
    end
    if (done1 && (state1 == ST_ACTIVE)) begin
      next_state1     = ST_DONE;
      next_complete   = 1'b1;
      next_complete_ch = 1'b1;
    end

    if (cmd_valid) begin
      if (cmd_ch == 1'b0) begin
        sel_done      = done0;
        sel_remaining = remaining0;
        sel_credits   = credits0;
        sel_state     = state0;
        sel_active    = (state0 == ST_ACTIVE);
      end else begin
        sel_done      = done1;
        sel_remaining = remaining1;
        sel_credits   = credits1;
        sel_state     = state1;
        sel_active    = (state1 == ST_ACTIVE);
      end

      if (cmd_op == OP_INC) begin
        if (sel_active && !sel_done && (sel_credits < MAX_CREDIT)) begin
          if (cmd_ch == 1'b0) begin
            next_credits0 = credits0 + ONE8;
          end else begin
            next_credits1 = credits1 + ONE8;
          end
        end else begin
          next_dropped = 1'b1;
        end
      end else if (cmd_op == OP_LOAD) begin
        if (sel_state == ST_IDLE) begin
          if (cmd_len == ZERO8) begin
            next_dropped = 1'b1;
          end else if (cmd_len <= sel_credits) begin
            if (cmd_ch == 1'b0) begin
              next_remaining0 = cmd_len;
              next_credits0   = credits0 - cmd_len;
              next_state0     = ST_ACTIVE;
            end else begin
              next_remaining1 = cmd_len;
              next_credits1   = credits1 - cmd_len;
              next_state1     = ST_ACTIVE;
            end
          end else begin
            next_dropped = 1'b1;
          end
        end else begin
          next_dropped = 1'b1;
        end
      end else if (cmd_op == OP_DISCARD) begin
        if (sel_state == ST_ACTIVE) begin
          if (cmd_ch == 1'b0) begin
            next_remaining0 = ZERO8;
            next_state0     = ST_IDLE;
          end else begin
            next_remaining1 = ZERO8;
            next_state1     = ST_IDLE;
          end
        end else begin
          next_dropped = 1'b1;
        end
      end else begin
        next_dropped = 1'b0;
      end
    end

    next_busy = (next_state0 == ST_ACTIVE) || (next_state1 == ST_ACTIVE);
  end

  always @(posedge clk) begin
    if (rst) begin
      busy        <= 1'b0;
      dropped     <= 1'b0;
      complete    <= 1'b0;
      complete_ch <= 1'b0;
      remaining0  <= ZERO8;
      remaining1  <= ZERO8;
      credits0    <= ZERO8;
      credits1    <= ZERO8;
      state0      <= ST_IDLE;
      state1      <= ST_IDLE;
    end else begin
      busy        <= next_busy;
      dropped     <= next_dropped;
      complete    <= next_complete;
      complete_ch <= next_complete_ch;
      remaining0  <= next_remaining0;
      remaining1  <= next_remaining1;
      credits0    <= next_credits0;
      credits1    <= next_credits1;
      state0      <= next_state0;
      state1      <= next_state1;
    end
  end
endmodule

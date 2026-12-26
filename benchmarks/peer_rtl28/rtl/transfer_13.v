module transfer_13 (
  input wire clk,
  input wire rst,
  input wire enable,
  input wire manual_override,
  input wire manual_alarm,
  input wire inhibit,
  input wire [7:0] moisture_level,
  input wire [7:0] rise_threshold,
  input wire [7:0] fall_threshold,
  input wire [3:0] qualify_count,
  input wire [7:0] inhibit_count,
  output reg alarm,
  output reg alarm_active,
  output reg alarm_inhibited,
  output reg rise_qualified,
  output reg fall_qualified,
  output reg override_active,
  output reg [7:0] inhibit_timer,
  output reg [3:0] consecutive_count
);

  localparam [1:0] STATE_IDLE = 2'b00;
  localparam [1:0] STATE_RISE = 2'b01;
  localparam [1:0] STATE_ALARM = 2'b10;
  localparam [1:0] STATE_FALL = 2'b11;

  reg [1:0] state;
  reg [1:0] next_state;
  reg next_alarm;
  reg next_alarm_active;
  reg next_alarm_inhibited;
  reg next_rise_qualified;
  reg next_fall_qualified;
  reg next_override_active;
  reg [7:0] next_inhibit_timer;
  reg [3:0] next_consecutive_count;
  reg rise_condition;
  reg fall_condition;
  reg qualify_reached;
  reg inhibit_running;
  reg inhibit_start;

  always @* begin
    next_state = state;
    next_alarm = alarm;
    next_alarm_active = alarm_active;
    next_alarm_inhibited = alarm_inhibited;
    next_rise_qualified = rise_qualified;
    next_fall_qualified = fall_qualified;
    next_override_active = override_active;
    next_inhibit_timer = inhibit_timer;
    next_consecutive_count = consecutive_count;

    rise_condition = moisture_level >= rise_threshold;
    fall_condition = moisture_level <= fall_threshold;
    qualify_reached = consecutive_count >= qualify_count;
    inhibit_running = inhibit_timer != 8'd0;
    inhibit_start = inhibit && (inhibit_count != 8'd0);

    next_override_active = manual_override;
    next_alarm_inhibited = inhibit_running || inhibit_start;

    if (inhibit_start) begin
      next_inhibit_timer = inhibit_count;
    end else if (inhibit_running) begin
      next_inhibit_timer = inhibit_timer - 8'd1;
    end else begin
      next_inhibit_timer = 8'd0;
    end

    if (!enable) begin
      next_state = STATE_IDLE;
      next_alarm = 1'b0;
      next_alarm_active = 1'b0;
      next_rise_qualified = 1'b0;
      next_fall_qualified = 1'b0;
      next_consecutive_count = 4'd0;
    end else if (manual_override) begin
      next_state = manual_alarm ? STATE_ALARM : STATE_IDLE;
      next_alarm = manual_alarm;
      next_alarm_active = manual_alarm;
      next_rise_qualified = 1'b0;
      next_fall_qualified = 1'b0;
      next_consecutive_count = 4'd0;
    end else begin
      case (state)
        STATE_IDLE: begin
          next_alarm = 1'b0;
          next_alarm_active = 1'b0;
          next_rise_qualified = 1'b0;
          next_fall_qualified = 1'b0;
          next_consecutive_count = 4'd0;
          if (rise_condition) begin
            next_state = STATE_RISE;
            next_consecutive_count = 4'd1;
          end else begin
            next_state = STATE_IDLE;
          end
        end

        STATE_RISE: begin
          next_alarm = 1'b0;
          next_alarm_active = 1'b0;
          next_fall_qualified = 1'b0;
          if (rise_condition) begin
            if (qualify_reached) begin
              next_state = STATE_ALARM;
              next_alarm = 1'b1;
              next_alarm_active = 1'b1;
              next_rise_qualified = 1'b1;
              next_consecutive_count = 4'd0;
            end else begin
              next_state = STATE_RISE;
              next_rise_qualified = 1'b0;
              next_consecutive_count = consecutive_count + 4'd1;
            end
          end else begin
            next_state = STATE_IDLE;
            next_rise_qualified = 1'b0;
            next_consecutive_count = 4'd0;
          end
        end

        STATE_ALARM: begin
          next_alarm = 1'b1;
          next_alarm_active = 1'b1;
          next_rise_qualified = 1'b0;
          next_fall_qualified = 1'b0;
          next_consecutive_count = 4'd0;
          if (!fall_condition) begin
            next_state = STATE_ALARM;
          end else begin
            next_state = STATE_FALL;
            next_consecutive_count = 4'd1;
          end
        end

        STATE_FALL: begin
          next_alarm = 1'b1;
          next_alarm_active = 1'b1;
          next_rise_qualified = 1'b0;
          if (fall_condition) begin
            if (qualify_reached) begin
              next_state = STATE_IDLE;
              next_alarm = 1'b0;
              next_alarm_active = 1'b0;
              next_fall_qualified = 1'b1;
              next_consecutive_count = 4'd0;
            end else begin
              next_state = STATE_FALL;
              next_fall_qualified = 1'b0;
              next_consecutive_count = consecutive_count + 4'd1;
            end
          end else begin
            next_state = STATE_ALARM;
            next_fall_qualified = 1'b0;
            next_consecutive_count = 4'd0;
          end
        end

        default: begin
          next_state = STATE_IDLE;
          next_alarm = 1'b0;
          next_alarm_active = 1'b0;
          next_rise_qualified = 1'b0;
          next_fall_qualified = 1'b0;
          next_consecutive_count = 4'd0;
        end
      endcase
    end
  end

  always @(posedge clk) begin
    if (rst) begin
      state <= STATE_IDLE;
      alarm <= 1'b0;
      alarm_active <= 1'b0;
      alarm_inhibited <= 1'b0;
      rise_qualified <= 1'b0;
      fall_qualified <= 1'b0;
      override_active <= 1'b0;
      inhibit_timer <= 8'd0;
      consecutive_count <= 4'd0;
    end else begin
      state <= next_state;
      alarm <= next_alarm;
      alarm_active <= next_alarm_active;
      alarm_inhibited <= next_alarm_inhibited;
      rise_qualified <= next_rise_qualified;
      fall_qualified <= next_fall_qualified;
      override_active <= next_override_active;
      inhibit_timer <= next_inhibit_timer;
      consecutive_count <= next_consecutive_count;
    end
  end

endmodule

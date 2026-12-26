module transfer_14 (
    input wire clk,
    input wire rst,
    input wire door_closed,
    input wire button_left,
    input wire button_right,
    input wire emergency_stop,
    input wire fault_ack,
    input wire start_request,
    output reg press_extend,
    output reg press_return,
    output reg vent_open,
    output reg fault_latched,
    output reg ready,
    output reg busy,
    output reg [2:0] state_code,
    output reg [2:0] timer_count
);

    localparam [2:0] ST_IDLE = 3'd0;
    localparam [2:0] ST_EXTEND = 3'd1;
    localparam [2:0] ST_HOLD = 3'd2;
    localparam [2:0] ST_RETURN = 3'd3;
    localparam [2:0] ST_VENT = 3'd4;
    localparam [2:0] ST_FAULT = 3'd5;

    localparam [2:0] EXTEND_TIME = 3'd4;
    localparam [2:0] HOLD_TIME = 3'd2;
    localparam [2:0] RETURN_TIME = 3'd4;
    localparam [2:0] VENT_TIME = 3'd3;

    reg [2:0] state;
    reg [2:0] next_state;
    reg [2:0] next_timer;
    reg next_extend;
    reg next_return;
    reg next_vent;
    reg next_fault;
    reg next_ready;
    reg next_busy;
    reg start_ok;

    always @* begin
        next_state = state;
        next_timer = timer_count;
        next_extend = 1'b0;
        next_return = 1'b0;
        next_vent = 1'b0;
        next_fault = fault_latched;
        next_ready = 1'b0;
        next_busy = 1'b0;
        start_ok = door_closed && button_left && button_right && start_request;

        if (emergency_stop) begin
            next_state = ST_VENT;
            next_timer = VENT_TIME;
            next_vent = 1'b1;
            next_fault = 1'b1;
            next_busy = 1'b1;
        end else begin
            case (state)
                ST_IDLE: begin
                    next_ready = 1'b1;
                    if (fault_latched) begin
                        next_state = ST_FAULT;
                        next_fault = 1'b1;
                    end else if (start_ok) begin
                        next_state = ST_EXTEND;
                        next_timer = EXTEND_TIME;
                        next_extend = 1'b1;
                        next_busy = 1'b1;
                    end
                end
                ST_EXTEND: begin
                    next_extend = 1'b1;
                    next_busy = 1'b1;
                    if (!door_closed) begin
                        next_state = ST_FAULT;
                        next_fault = 1'b1;
                        next_extend = 1'b0;
                    end else if (timer_count == 3'd1) begin
                        next_state = ST_HOLD;
                        next_timer = HOLD_TIME;
                        next_extend = 1'b1;
                    end else begin
                        next_timer = timer_count - 3'd1;
                    end
                end
                ST_HOLD: begin
                    next_extend = 1'b1;
                    next_busy = 1'b1;
                    if (!door_closed) begin
                        next_state = ST_FAULT;
                        next_fault = 1'b1;
                        next_extend = 1'b0;
                    end else if (timer_count == 3'd1) begin
                        next_state = ST_RETURN;
                        next_timer = RETURN_TIME;
                        next_extend = 1'b0;
                        next_return = 1'b1;
                    end else begin
                        next_timer = timer_count - 3'd1;
                    end
                end
                ST_RETURN: begin
                    next_return = 1'b1;
                    next_busy = 1'b1;
                    if (timer_count == 3'd1) begin
                        next_state = ST_IDLE;
                        next_timer = 3'd0;
                        next_return = 1'b0;
                        next_ready = 1'b1;
                    end else begin
                        next_timer = timer_count - 3'd1;
                    end
                end
                ST_VENT: begin
                    next_vent = 1'b1;
                    next_busy = 1'b1;
                    if (timer_count == 3'd1) begin
                        next_state = ST_FAULT;
                        next_timer = 3'd0;
                        next_vent = 1'b0;
                        next_fault = 1'b1;
                    end else begin
                        next_timer = timer_count - 3'd1;
                    end
                end
                ST_FAULT: begin
                    next_fault = 1'b1;
                    next_busy = 1'b0;
                    if (fault_ack && door_closed) begin
                        next_state = ST_IDLE;
                        next_timer = 3'd0;
                        next_fault = 1'b0;
                        next_ready = 1'b1;
                    end
                end
                default: begin
                    next_state = ST_FAULT;
                    next_timer = 3'd0;
                    next_fault = 1'b1;
                    next_busy = 1'b0;
                end
            endcase
        end
    end

    always @(posedge clk) begin
        if (rst) begin
            state <= ST_IDLE;
            timer_count <= 3'd0;
            press_extend <= 1'b0;
            press_return <= 1'b0;
            vent_open <= 1'b0;
            fault_latched <= 1'b0;
            ready <= 1'b1;
            busy <= 1'b0;
            state_code <= ST_IDLE;
        end else begin
            state <= next_state;
            timer_count <= next_timer;
            press_extend <= next_extend;
            press_return <= next_return;
            vent_open <= next_vent;
            fault_latched <= next_fault;
            ready <= next_ready;
            busy <= next_busy;
            state_code <= next_state;
        end
    end

endmodule

module probe72_12 (
    input clk,
    input rst_n,
    input enable,
    input restart,
    input cfg_write,
    input [9:0] cfg_limit,
    input [9:0] cfg_match_a,
    input [9:0] cfg_match_b,
    input [3:0] cfg_divisor,
    input [2:0] irq_enable,
    input [2:0] irq_ack,
    output reg [9:0] counter,
    output reg pending,
    output reg pulse_a,
    output reg pulse_b,
    output reg wrap,
    output reg [2:0] irq_status,
    output irq
);
reg [9:0] limit;
reg [9:0] match_a;
reg [9:0] match_b;
reg [3:0] divisor;
reg [9:0] limit_buf;
reg [9:0] match_a_buf;
reg [9:0] match_b_buf;
reg [3:0] divisor_buf;
reg [3:0] phase;
wire tick = enable && !restart && (phase >= divisor);
wire end_cycle = tick && (counter >= limit);
wire event_a = tick && (counter == match_a);
wire event_b = tick && (counter == match_b);
wire update = !enable || restart || end_cycle;
always @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
        pending <= 1'b0;
        limit_buf <= 10'd0;
        match_a_buf <= 10'd0;
        match_b_buf <= 10'd0;
        divisor_buf <= 4'd0;
    end else begin
        if (cfg_write) begin
            limit_buf <= cfg_limit;
            match_a_buf <= cfg_match_a;
            match_b_buf <= cfg_match_b;
            divisor_buf <= cfg_divisor;
        end
        if (update)
            pending <= 1'b0;
        else if (cfg_write)
            pending <= 1'b1;
    end
end
always @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
        limit <= 10'd255;
        match_a <= 10'd64;
        match_b <= 10'd192;
        divisor <= 4'd0;
    end else if (update) begin
        if (cfg_write) begin
            limit <= cfg_limit;
            match_a <= cfg_match_a;
            match_b <= cfg_match_b;
            divisor <= cfg_divisor;
        end else if (pending) begin
            limit <= limit_buf;
            match_a <= match_a_buf;
            match_b <= match_b_buf;
            divisor <= divisor_buf;
        end
    end
end
always @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
        counter <= 10'd0;
        phase <= 4'd0;
    end else if (restart) begin
        counter <= 10'd0;
        phase <= 4'd0;
    end else if (enable) begin
        if (tick) begin
            phase <= 4'd0;
            if (end_cycle)
                counter <= 10'd0;
            else
                counter <= counter + 10'd1;
        end else begin
            phase <= phase + 4'd1;
        end
    end
end
always @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
        pulse_a <= 1'b0;
        pulse_b <= 1'b0;
        wrap <= 1'b0;
    end else begin
        pulse_a <= event_a;
        pulse_b <= event_b;
        wrap <= end_cycle;
    end
end
always @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
        irq_status <= 3'd0;
    end else begin
        if (event_a)
            irq_status[0] <= 1'b1;
        else if (irq_ack[0])
            irq_status[0] <= 1'b0;
        if (event_b)
            irq_status[1] <= 1'b1;
        else if (irq_ack[1])
            irq_status[1] <= 1'b0;
        if (end_cycle)
            irq_status[2] <= 1'b1;
        else if (irq_ack[2])
            irq_status[2] <= 1'b0;
    end
end
assign irq = |(irq_status & irq_enable);
endmodule

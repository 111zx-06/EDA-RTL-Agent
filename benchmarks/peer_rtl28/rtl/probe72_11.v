module probe72_11 (
    input clk,
    input rst_n,
    input flush,
    input sample_valid,
    output sample_ready,
    input [7:0] sample,
    input sample_error,
    input last,
    input report_ready,
    output reg report_valid,
    output reg [5:0] report_count,
    output reg [7:0] report_min,
    output reg [7:0] report_max,
    output reg [13:0] report_sum,
    output reg report_error,
    output reg report_split
);
reg [5:0] count;
reg [7:0] min_val;
reg [7:0] max_val;
reg [13:0] total;
reg had_error;
wire at_limit = count == 6'd62;
wire finish = last | at_limit;
assign sample_ready = ~flush & (~finish | ~report_valid | report_ready);
wire take = sample_valid & sample_ready;
reg [7:0] min_next;
reg [7:0] max_next;
always @* begin
    if (count == 6'd0) begin
        min_next = sample;
        max_next = sample;
    end else begin
        if (sample < min_val)
            min_next = sample;
        else
            min_next = min_val;
        if (sample > max_val)
            max_next = sample;
        else
            max_next = max_val;
    end
end
wire [13:0] sum_next = total + {6'd0, sample};
wire [5:0] count_next = count + 6'd1;
wire error_next = had_error | sample_error;
always @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
        count <= 6'd0;
        min_val <= 8'd0;
        max_val <= 8'd0;
        total <= 14'd0;
        had_error <= 1'b0;
    end else if (flush) begin
        count <= 6'd0;
        total <= 14'd0;
        had_error <= 1'b0;
    end else if (take) begin
        if (finish) begin
            count <= 6'd0;
            total <= 14'd0;
            had_error <= 1'b0;
        end else begin
            count <= count_next;
            min_val <= min_next;
            max_val <= max_next;
            total <= sum_next;
            had_error <= error_next;
        end
    end
end
always @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
        report_valid <= 1'b0;
        report_count <= 6'd0;
        report_min <= 8'd0;
        report_max <= 8'd0;
        report_sum <= 14'd0;
        report_error <= 1'b0;
        report_split <= 1'b0;
    end else if (flush) begin
        report_valid <= 1'b0;
    end else if (take && finish) begin
        report_valid <= 1'b1;
        report_count <= count_next;
        report_min <= min_next;
        report_max <= max_next;
        report_sum <= sum_next;
        report_error <= error_next;
        report_split <= at_limit & ~last;
    end else if (report_ready) begin
        report_valid <= 1'b0;
    end
end
endmodule

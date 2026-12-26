module probe72_09 (
    input [3:0] request,
    input [3:0] blocked,
    input [3:0] urgent,
    input [4:0] age0,
    input [4:0] age1,
    input [4:0] age2,
    input [4:0] age3,
    input [1:0] first,
    input [11:0] data0,
    input [11:0] data1,
    input [11:0] data2,
    input [11:0] data3,
    output reg [3:0] grant,
    output reg [1:0] source,
    output reg [11:0] data,
    output reg [1:0] next_first,
    output waiting
);
wire [3:0] ready = request & ~blocked;
wire [1:0] tie0 = first - 2'd1;
wire [1:0] tie1 = first - 2'd2;
wire [1:0] tie2 = first - 2'd3;
wire [1:0] tie3 = first;
wire [8:0] rank0 = {ready[0], urgent[0], age0, tie0};
wire [8:0] rank1 = {ready[1], urgent[1], age1, tie1};
wire [8:0] rank2 = {ready[2], urgent[2], age2, tie2};
wire [8:0] rank3 = {ready[3], urgent[3], age3, tie3};
reg [8:0] rank_lo;
reg [8:0] rank_hi;
reg [1:0] src_lo;
reg [1:0] src_hi;
reg [11:0] word_lo;
reg [11:0] word_hi;
always @* begin
    if (rank0 > rank1) begin
        rank_lo = rank0;
        src_lo = 2'd0;
        word_lo = data0;
    end else begin
        rank_lo = rank1;
        src_lo = 2'd1;
        word_lo = data1;
    end
    if (rank2 > rank3) begin
        rank_hi = rank2;
        src_hi = 2'd2;
        word_hi = data2;
    end else begin
        rank_hi = rank3;
        src_hi = 2'd3;
        word_hi = data3;
    end
end
always @* begin
    source = 2'd0;
    data = 12'd0;
    grant = 4'd0;
    next_first = first;
    if (|ready) begin
        if (rank_lo > rank_hi) begin
            source = src_lo;
            data = word_lo;
        end else begin
            source = src_hi;
            data = word_hi;
        end
        case (source)
            2'd0: begin
                grant = 4'b0001;
                next_first = 2'd1;
            end
            2'd1: begin
                grant = 4'b0010;
                next_first = 2'd2;
            end
            2'd2: begin
                grant = 4'b0100;
                next_first = 2'd3;
            end
            2'd3: begin
                grant = 4'b1000;
                next_first = 2'd0;
            end
        endcase
    end
end
assign waiting = |(request & ~grant);
endmodule

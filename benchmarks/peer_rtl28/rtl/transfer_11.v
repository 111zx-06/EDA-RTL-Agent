module transfer_11 (
    input wire clk,
    input wire rst,
    input wire [7:0] token_value,
    input wire [1:0] command,
    input wire [7:0] penalty_value,
    output reg [7:0] player_a_score,
    output reg [7:0] player_b_score,
    output reg [1:0] active_player,
    output reg [7:0] leader_score,
    output reg [1:0] leader_id,
    output reg [7:0] capacity_limit,
    output reg [7:0] turn_count,
    output reg round_complete,
    output reg winner_valid,
    output reg [1:0] winner_id,
    output reg [7:0] winner_score,
    output reg skip_pending
);

    localparam [1:0] CMD_ADD = 2'b00;
    localparam [1:0] CMD_PENALTY = 2'b01;
    localparam [1:0] CMD_SKIP = 2'b10;
    localparam [1:0] CMD_RESET_ROUND = 2'b11;

    localparam [1:0] PLAYER_A = 2'b00;
    localparam [1:0] PLAYER_B = 2'b01;
    localparam [1:0] NO_LEADER = 2'b10;
    localparam [1:0] NO_WINNER = 2'b11;

    localparam [7:0] ZERO_SCORE = 8'd0;
    localparam [7:0] DEFAULT_CAPACITY = 8'd100;
    localparam [7:0] MAX_SCORE = 8'd255;
    localparam [7:0] ONE_TURN = 8'd1;

    reg [7:0] next_player_a_score;
    reg [7:0] next_player_b_score;
    reg [1:0] next_active_player;
    reg [7:0] next_leader_score;
    reg [1:0] next_leader_id;
    reg [7:0] next_capacity_limit;
    reg [7:0] next_turn_count;
    reg next_round_complete;
    reg next_winner_valid;
    reg [1:0] next_winner_id;
    reg [7:0] next_winner_score;
    reg next_skip_pending;
    reg [8:0] sum_value;
    reg [8:0] penalty_sum;
    reg [7:0] adjusted_score;

    always @* begin
        next_player_a_score = player_a_score;
        next_player_b_score = player_b_score;
        next_active_player = active_player;
        next_leader_score = leader_score;
        next_leader_id = leader_id;
        next_capacity_limit = capacity_limit;
        next_turn_count = turn_count;
        next_round_complete = round_complete;
        next_winner_valid = winner_valid;
        next_winner_id = winner_id;
        next_winner_score = winner_score;
        next_skip_pending = skip_pending;
        sum_value = 9'd0;
        penalty_sum = 9'd0;
        adjusted_score = 8'd0;

        if (command == CMD_RESET_ROUND) begin
            next_player_a_score = ZERO_SCORE;
            next_player_b_score = ZERO_SCORE;
            next_active_player = PLAYER_A;
            next_leader_score = ZERO_SCORE;
            next_leader_id = NO_LEADER;
            next_capacity_limit = DEFAULT_CAPACITY;
            next_turn_count = ZERO_SCORE;
            next_round_complete = 1'b0;
            next_winner_valid = 1'b0;
            next_winner_id = NO_WINNER;
            next_winner_score = ZERO_SCORE;
            next_skip_pending = 1'b0;
        end else begin
            if (skip_pending == 1'b1) begin
                next_skip_pending = 1'b0;
                if (active_player == PLAYER_A) begin
                    next_active_player = PLAYER_B;
                end else begin
                    next_active_player = PLAYER_A;
                end
            end else if (command == CMD_SKIP) begin
                next_skip_pending = 1'b1;
                if (active_player == PLAYER_A) begin
                    next_active_player = PLAYER_B;
                end else begin
                    next_active_player = PLAYER_A;
                end
            end else if (command == CMD_ADD) begin
                sum_value = {1'b0, token_value};
                if (active_player == PLAYER_A) begin
                    sum_value = {1'b0, player_a_score} + {1'b0, token_value};
                    if (sum_value > {1'b0, capacity_limit}) begin
                        next_player_a_score = capacity_limit;
                    end else begin
                        next_player_a_score = sum_value[7:0];
                    end
                end else begin
                    sum_value = {1'b0, player_b_score} + {1'b0, token_value};
                    if (sum_value > {1'b0, capacity_limit}) begin
                        next_player_b_score = capacity_limit;
                    end else begin
                        next_player_b_score = sum_value[7:0];
                    end
                end
                if (next_player_a_score >= next_player_b_score) begin
                    next_leader_score = next_player_a_score;
                    next_leader_id = PLAYER_A;
                end else begin
                    next_leader_score = next_player_b_score;
                    next_leader_id = PLAYER_B;
                end
                if (next_player_a_score >= capacity_limit) begin
                    next_round_complete = 1'b1;
                    next_winner_valid = 1'b1;
                    next_winner_id = PLAYER_A;
                    next_winner_score = next_player_a_score;
                end else if (next_player_b_score >= capacity_limit) begin
                    next_round_complete = 1'b1;
                    next_winner_valid = 1'b1;
                    next_winner_id = PLAYER_B;
                    next_winner_score = next_player_b_score;
                end
                if (active_player == PLAYER_A) begin
                    next_active_player = PLAYER_B;
                end else begin
                    next_active_player = PLAYER_A;
                end
            end else if (command == CMD_PENALTY) begin
                penalty_sum = {1'b0, penalty_value};
                if (active_player == PLAYER_A) begin
                    if (player_a_score > penalty_value) begin
                        adjusted_score = player_a_score - penalty_value;
                    end else begin
                        adjusted_score = ZERO_SCORE;
                    end
                    next_player_a_score = adjusted_score;
                end else begin
                    if (player_b_score > penalty_value) begin
                        adjusted_score = player_b_score - penalty_value;
                    end else begin
                        adjusted_score = ZERO_SCORE;
                    end
                    next_player_b_score = adjusted_score;
                end
                if (next_player_a_score >= next_player_b_score) begin
                    next_leader_score = next_player_a_score;
                    next_leader_id = PLAYER_A;
                end else begin
                    next_leader_score = next_player_b_score;
                    next_leader_id = PLAYER_B;
                end
                if (active_player == PLAYER_A) begin
                    next_active_player = PLAYER_B;
                end else begin
                    next_active_player = PLAYER_A;
                end
            end else begin
                if (active_player == PLAYER_A) begin
                    next_active_player = PLAYER_B;
                end else begin
                    next_active_player = PLAYER_A;
                end
            end
            if (round_complete == 1'b0) begin
                if (turn_count < MAX_SCORE) begin
                    next_turn_count = turn_count + ONE_TURN;
                end
            end
        end
    end

    always @(posedge clk) begin
        if (rst) begin
            player_a_score <= ZERO_SCORE;
            player_b_score <= ZERO_SCORE;
            active_player <= PLAYER_A;
            leader_score <= ZERO_SCORE;
            leader_id <= NO_LEADER;
            capacity_limit <= DEFAULT_CAPACITY;
            turn_count <= ZERO_SCORE;
            round_complete <= 1'b0;
            winner_valid <= 1'b0;
            winner_id <= NO_WINNER;
            winner_score <= ZERO_SCORE;
            skip_pending <= 1'b0;
        end else begin
            player_a_score <= next_player_a_score;
            player_b_score <= next_player_b_score;
            active_player <= next_active_player;
            leader_score <= next_leader_score;
            leader_id <= next_leader_id;
            capacity_limit <= next_capacity_limit;
            turn_count <= next_turn_count;
            round_complete <= next_round_complete;
            winner_valid <= next_winner_valid;
            winner_id <= next_winner_id;
            winner_score <= next_winner_score;
            skip_pending <= next_skip_pending;
        end
    end

endmodule

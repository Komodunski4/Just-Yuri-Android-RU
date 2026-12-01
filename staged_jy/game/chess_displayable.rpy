# BEGIN DEF

define THIS_PATH = '00-chess-engine/'
define IMAGE_PATH = 'images/'
define AUDIO_PATH = 'audio/'
define BIN_PATH = 'bin/'
define CHESSPIECES_PATH = THIS_PATH + IMAGE_PATH + 'chesspieces/'

define IMG_CHESSBOARD = THIS_PATH + IMAGE_PATH + 'chessboard.png'
define AUDIO_MOVE = THIS_PATH + AUDIO_PATH + 'move.wav'
define AUDIO_CAPTURE = THIS_PATH + AUDIO_PATH + 'capture.wav'
define AUDIO_PROMOTION = THIS_PATH + AUDIO_PATH + 'promotion.wav'
define AUDIO_CHECK = THIS_PATH + AUDIO_PATH + 'check.wav'
define AUDIO_CHECKMATE = THIS_PATH + AUDIO_PATH + 'checkmate.wav'
define AUDIO_DRAW = THIS_PATH + AUDIO_PATH + 'draw.wav'
define AUDIO_FLIP_BOARD = THIS_PATH + AUDIO_PATH + 'flip_board.wav'

# Scaled for comfortable touch play on 1280x720 (Android & PC)
define CHESS_OUTER_SIDE = 600
define LOC_LEN = 70
define CHESS_BOARD_SIDE_LEN = 560 # 8 * LOC_LEN
define CHESS_BOARD_PAD_X = 18
define CHESS_BOARD_PAD_Y = 17

define INDEX_MIN = 0
define INDEX_MAX = 7
define FILE_LETTERS = ('a', 'b', 'c', 'd', 'e', 'f', 'g', 'h')

define PROMOTION_RANK_WHITE = 6
define PROMOTION_RANK_BLACK = 1

define COLOR_HOVER = '#90ee9066'
define COLOR_SELECTED = '#40e0d0aa'
define COLOR_LEGAL_DST = '#38bdf899'
define COLOR_PREV_MOVE = '#a855f788'
define COLOR_WHITE = '#ffffff'

define TEXT_SIZE = 20
define TEXT_BUTTON_SIZE = 26

define PIECE_TYPES = ('p', 'r', 'b', 'n', 'k', 'q')

define NUM_HISTORY = 200

define MIN_MOVETIME = 100
define MAX_MOVETIME = 2000
define MIN_DEPTH = 1
define MAX_DEPTH = 20

define STARTING_FEN = 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1'

define WHITE = True
define BLACK = False

define INCHECK = 1
define THREEFOLD = 2
define FIFTYMOVES = 3
define DRAW = 4
define CHECKMATE = 5
define STALEMATE = 6

# END DEF

# BEGIN STYLE

style game_status_text is text:
    font 'DejaVuSans.ttf'
    color COLOR_WHITE
    size TEXT_SIZE

style promotion_piece is button:
    background '#2E1A47'
    hover_background '#6D28D9'
    selected_background '#7C3AED'
    padding (14, 8)
    xsize 76
    ysize 56

style promotion_piece_text is text:
    font 'DejaVuSans.ttf'
    size 30
    color '#E9D5FF'
    hover_color '#FFFFFF'
    selected_color '#FFFFFF'
    align (0.5, 0.5)

style control_button is button:
    background '#2E1A47'
    hover_background '#5B21B6'
    padding (16, 10)
    xsize 480
    ysize 52

style control_button_text is text:
    font 'DejaVuSans.ttf'
    size 20
    color '#F3E8FF'
    hover_color '#FFFFFF'
    align (0.5, 0.5)

# END STYLE

# BEGIN SCREEN

screen chess(fen, player_color, movetime, depth):

    modal True

    default hover_displayable = HoverDisplayable()
    default chess_displayable = ChessDisplayable(
        fen=fen,
        player_color=player_color,
        depth=depth
    )

    # Subtle dark backdrop so board and controls pop cleanly
    add Solid('#0B0612AA')

    # Schedule Stockfish move asynchronously right after player's move renders
    if chess_displayable.needs_ai_move():
        timer 0.08 action Function(chess_displayable.step_ai_move)

    # Large chessboard on the left (600x600 centered vertically)
    fixed xpos 48 ypos 60 xysize (CHESS_OUTER_SIDE, CHESS_OUTER_SIDE):
        add Transform(Image(IMG_CHESSBOARD), xysize=(CHESS_OUTER_SIDE, CHESS_OUTER_SIDE))
        fixed xpos CHESS_BOARD_PAD_X ypos CHESS_BOARD_PAD_Y xysize (CHESS_BOARD_SIDE_LEN, CHESS_BOARD_SIDE_LEN):
            add chess_displayable
            if not renpy.android:
                add hover_displayable

        if chess_displayable.game_status == CHECKMATE:
            timer 3.5 action [
                Return(chess_displayable.winner),
                Jump("chess_results")
            ]
        elif chess_displayable.game_status == STALEMATE:
            timer 3.5 action [
                Return(DRAW),
                Jump("chess_results")
            ]

    # Right control & status panel
    frame xpos 690 ypos 60 xsize 540 ysize 600 padding (24, 22) background '#1A0D28EC':
        vbox spacing 14 xfill True:

            if chess_displayable.uses_stockfish and chess_displayable.whose_turn != chess_displayable.player_color and chess_displayable.game_status not in (CHECKMATE, STALEMATE, DRAW):
                text jy_tr('Yuri is thinking...') font 'DejaVuSans.ttf' size 24 color '#E879F9'
            elif chess_displayable.whose_turn == WHITE:
                text __('Whose turn: White') font 'DejaVuSans.ttf' size 24 color '#FFFFFF'
            else:
                text __('Whose turn: Black') font 'DejaVuSans.ttf' size 24 color '#D8B4FE'

            if chess_displayable.game_status == CHECKMATE:
                text __('Checkmate') font 'DejaVuSans.ttf' size 22 color '#F43F5E'
            elif chess_displayable.game_status == STALEMATE:
                text __('Stalemate') font 'DejaVuSans.ttf' size 22 color '#FBBF24'
            elif chess_displayable.game_status == INCHECK:
                text __('In Check') font 'DejaVuSans.ttf' size 22 color '#FB7185'

            frame background '#26143D' padding (14, 10) xfill True ysize 135:
                vbox spacing 6:
                    text __('Most recent moves') font 'DejaVuSans.ttf' size 17 color '#C4B5FD'
                    if len(chess_displayable.history) == 0:
                        text '—' font 'DejaVuSans.ttf' size 17 color '#9CA3AF'
                    else:
                        $ _recent_moves = list(chess_displayable.history)[-6:]
                        text '  '.join([m.uci() for m in _recent_moves]) font 'DejaVuSans.ttf' size 18 color '#F3E8FF'

            textbutton ('⟲  ' + jy_tr('Undo move')):
                style 'control_button'
                action Function(chess_displayable.undo_move)

            textbutton ('↑↓  ' + jy_tr('Flip board view')):
                style 'control_button'
                action [
                    Play('sound', AUDIO_FLIP_BOARD),
                    Function(chess_displayable.flip_board)
                ]

            textbutton ('⚐  ' + jy_tr('Resign')):
                style 'control_button'
                background '#4C1D3D'
                hover_background '#701A4B'
                action [Confirm(__('Would you like to resign?'),
                    yes=[
                        Play('sound', AUDIO_DRAW),
                        Return(not chess_displayable.player_color if chess_displayable.player_color is not None else not chess_displayable.whose_turn),
                        Jump("chess_results")
                    ])]

            if chess_displayable.show_promotion_ui:
                frame background '#2E1065' padding (12, 10) xfill True:
                    vbox spacing 8:
                        text __('Select promotion piece type') font 'DejaVuSans.ttf' size 17 color '#FDE047'
                        hbox spacing 12:
                            textbutton '♛' action SetField(chess_displayable, 'promotion', 'q') style 'promotion_piece'
                            textbutton '♜' action SetField(chess_displayable, 'promotion', 'r') style 'promotion_piece'
                            textbutton '♝' action SetField(chess_displayable, 'promotion', 'b') style 'promotion_piece'
                            textbutton '♞' action SetField(chess_displayable, 'promotion', 'n') style 'promotion_piece'

# END SCREEN

init python:
    import os
    import sys
    import pygame
    from collections import deque

    import_dir = os.path.join(renpy.config.gamedir, THIS_PATH, 'python-packages')
    if import_dir not in sys.path:
        sys.path.append(import_dir)
    global_objects = {}

    import chess
    import chess.engine
    import subprocess

    STOCKFISH = None
    STARTUPINFO = None
    stockfish_dir = os.path.join(renpy.config.gamedir, THIS_PATH, BIN_PATH)

    if renpy.android:
        android_path = get_android_stockfish_path()
        if android_path:
            STOCKFISH = android_path
        else:
            STOCKFISH = os.path.join(stockfish_dir, 'stockfish-10-armv7')
    elif renpy.ios:
        STOCKFISH = os.path.join(stockfish_dir, 'stockfish-11-64')
    elif renpy.linux:
        STOCKFISH = os.path.join(stockfish_dir, 'stockfish_20011801_x64')
    elif renpy.macintosh:
        STOCKFISH = os.path.join(stockfish_dir, 'stockfish-11-64')
    elif renpy.windows:
        STOCKFISH = os.path.join(stockfish_dir, 'stockfish_20011801_x64.exe')
        STARTUPINFO = subprocess.STARTUPINFO()
        STARTUPINFO.dwFlags = subprocess.STARTF_USESHOWWINDOW
    else:
        raise Exception('No stockfish binary found for your system')

    build.executable(os.path.join(stockfish_dir, 'stockfish-11-64'))
    build.executable(os.path.join(stockfish_dir, 'stockfish_20011801_x64'))

    class HoverDisplayable(renpy.Displayable):
        def __init__(self):
            super(HoverDisplayable, self).__init__()
            self.hover_coord = None
            self.hover_img = Solid(COLOR_HOVER, xsize=LOC_LEN, ysize=LOC_LEN)

        def render(self, width, height, st, at):
            render = renpy.Render(CHESS_BOARD_SIDE_LEN, CHESS_BOARD_SIDE_LEN)
            if self.hover_coord:
                render.place(self.hover_img,
                    x=self.hover_coord[0], y=self.hover_coord[1],
                    width=LOC_LEN, height=LOC_LEN)
            return render

        def event(self, ev, x, y, st):
            if 0 <= x < CHESS_BOARD_SIDE_LEN and 0 <= y < CHESS_BOARD_SIDE_LEN and ev.type == pygame.MOUSEMOTION:
                new_coord = round_coord(x, y)
                if new_coord != self.hover_coord:
                    self.hover_coord = new_coord
                    renpy.redraw(self, 0)

    class ChessDisplayable(renpy.Displayable):
        def __init__(self, fen=STARTING_FEN, player_color=None, depth=10):
            super(ChessDisplayable, self).__init__()
            self.board = chess.Board(fen)

            self.whose_turn = WHITE
            self.has_flipped_board = False
            self.ai_busy = False

            self.history = deque([], NUM_HISTORY)
            self.player_color = player_color

            if self.player_color is None:
                self.bottom_color = WHITE
                self.uses_stockfish = False
            else:
                self.bottom_color = self.player_color
                self.uses_stockfish = True
                self.engine = global_objects.get('STOCKFISH_ENGINE')
                depth = depth if MIN_DEPTH <= depth <= MAX_DEPTH else MAX_DEPTH
                self.engine_limit = chess.engine.Limit(depth=depth, time=1.2)

            self.selected_img = Solid(COLOR_SELECTED, xsize=LOC_LEN, ysize=LOC_LEN)
            self.legal_dst_img = Solid(COLOR_LEGAL_DST, xsize=LOC_LEN, ysize=LOC_LEN)
            self.highlight_img = Solid(COLOR_PREV_MOVE, xsize=LOC_LEN, ysize=LOC_LEN)
            self.piece_imgs = self.load_piece_imgs()

            self.src_coord = None
            self.legal_dsts = []
            self.highlighted_squares = []

            self.show_promotion_ui = False
            self.promotion = None

            self.game_status = None
            self.winner = None

        def needs_ai_move(self):
            return (
                self.uses_stockfish
                and not self.ai_busy
                and self.whose_turn != self.player_color
                and self.game_status not in (CHECKMATE, STALEMATE, DRAW)
            )

        def step_ai_move(self):
            if not self.needs_ai_move() or self.engine is None:
                return
            self.ai_busy = True
            try:
                result = self.engine.play(self.board, self.engine_limit)
                if result and result.move:
                    self.make_move(result.move)
            except Exception as e:
                renpy.notify('Engine error: %s' % str(e))
            finally:
                self.ai_busy = False
                renpy.redraw(self, 0)
                renpy.restart_interaction()

        def flip_board(self):
            self.bottom_color = not self.bottom_color
            self.src_coord = None
            self.legal_dsts = []
            renpy.redraw(self, 0)
            renpy.restart_interaction()

        def render(self, width, height, st, at):
            render = renpy.Render(CHESS_BOARD_SIDE_LEN, CHESS_BOARD_SIDE_LEN)

            for file_idx, rank_idx in self.highlighted_squares:
                square_coord = indices_to_coord(file_idx, rank_idx, bottom_color=self.bottom_color)
                render.place(self.highlight_img, x=square_coord[0], y=square_coord[1], width=LOC_LEN, height=LOC_LEN)

            if self.src_coord:
                render.place(self.selected_img,
                    x=self.src_coord[0], y=self.src_coord[1],
                    width=LOC_LEN, height=LOC_LEN)

            for file_idx, rank_idx in self.legal_dsts:
                square_coord = indices_to_coord(file_idx, rank_idx, bottom_color=self.bottom_color)
                render.place(self.legal_dst_img, x=square_coord[0], y=square_coord[1], width=LOC_LEN, height=LOC_LEN)

            for file_idx in range(INDEX_MIN, INDEX_MAX + 1):
                for rank_idx in range(INDEX_MIN, INDEX_MAX + 1):
                    piece = self.board.piece_at(chess.square(file_idx, rank_idx))
                    if piece and piece.symbol() in self.piece_imgs:
                        piece_coord = indices_to_coord(file_idx, rank_idx, bottom_color=self.bottom_color)
                        render.place(self.piece_imgs[piece.symbol()],
                            x=piece_coord[0], y=piece_coord[1], width=LOC_LEN, height=LOC_LEN)

            return render

        def event(self, ev, x, y, st):
            if self.game_status in (CHECKMATE, STALEMATE, DRAW):
                return

            if self.uses_stockfish and self.whose_turn != self.player_color:
                return

            if (
                0 <= x < CHESS_BOARD_SIDE_LEN
                and 0 <= y < CHESS_BOARD_SIDE_LEN
                and ev.type == pygame.MOUSEBUTTONDOWN
                and getattr(ev, 'button', 1) == 1
            ):
                if self.src_coord is None:
                    src_coord = round_coord(x, y)
                    src_file, src_rank = coord_to_square(src_coord, bottom_color=self.bottom_color)
                    piece = self.board.piece_at(chess.square(src_file, src_rank))
                    if piece and piece.color == self.whose_turn:
                        self.src_coord = src_coord
                        self.get_legal_dsts(src_file, src_rank)
                        if self.has_promoting_piece(src_file, src_rank):
                            self.show_promotion_ui = True
                            self.promotion = 'q'
                        else:
                            self.show_promotion_ui = False
                            self.promotion = None
                        renpy.redraw(self, 0)
                        renpy.restart_interaction()
                else:
                    dst_coord = round_coord(x, y)
                    dst_file, dst_rank = coord_to_square(dst_coord, bottom_color=self.bottom_color)
                    src_file, src_rank = coord_to_square(self.src_coord, bottom_color=self.bottom_color)

                    if dst_file == src_file and dst_rank == src_rank:
                        self.src_coord = None
                        self.show_promotion_ui = False
                        self.legal_dsts = []
                        renpy.redraw(self, 0)
                        renpy.restart_interaction()
                        return

                    # Check legal move first (or capture/castle), then fallback to reselecting own piece
                    promo = self.promotion if self.show_promotion_ui else None
                    move = chess.Move(
                        chess.square(src_file, src_rank),
                        chess.square(dst_file, dst_rank),
                        promo
                    )

                    if move in self.board.legal_moves:
                        self.make_move(move)
                        renpy.restart_interaction()
                        return

                    # Default promotion to queen if pawn reaches promotion rank and user didn't pick another piece
                    if not promo and self.has_promoting_piece(src_file, src_rank):
                        q_move = chess.Move(chess.square(src_file, src_rank), chess.square(dst_file, dst_rank), chess.QUEEN)
                        if q_move in self.board.legal_moves:
                            self.make_move(q_move)
                            renpy.restart_interaction()
                            return

                    piece = self.board.piece_at(chess.square(dst_file, dst_rank))
                    if piece and piece.color == self.whose_turn:
                        self.src_coord = dst_coord
                        src_file, src_rank = dst_file, dst_rank
                        self.get_legal_dsts(src_file, src_rank)
                        if self.has_promoting_piece(src_file, src_rank):
                            self.show_promotion_ui = True
                            self.promotion = 'q'
                        else:
                            self.show_promotion_ui = False
                            self.promotion = None
                        renpy.redraw(self, 0)
                        renpy.restart_interaction()
                        return

                    if self.show_promotion_ui and not move.promotion:
                        renpy.notify(jy_tr('Please select a piece type to promote to'))
                    else:
                        self.src_coord = None
                        self.legal_dsts = []
                        self.show_promotion_ui = False
                        renpy.redraw(self, 0)
                        renpy.restart_interaction()

        def load_piece_imgs(self):
            piece_imgs = {}
            for piece in PIECE_TYPES:
                w_cand = os.path.join(CHESSPIECES_PATH, 'w' + piece + '.png')
                if not renpy.loadable(w_cand):
                    w_cand = os.path.join(CHESSPIECES_PATH, 'w' + piece.upper() + '.png')
                b_cand = os.path.join(CHESSPIECES_PATH, 'b' + piece + '.png')
                if not renpy.loadable(b_cand):
                    b_cand = os.path.join(CHESSPIECES_PATH, 'b' + piece.upper() + '.png')
                piece_imgs[piece.upper()] = Transform(Image(w_cand), xysize=(LOC_LEN, LOC_LEN))
                piece_imgs[piece] = Transform(Image(b_cand), xysize=(LOC_LEN, LOC_LEN))
            return piece_imgs

        def has_promoting_piece(self, file_idx, rank_idx):
            piece = self.board.piece_at(chess.square(file_idx, rank_idx))
            if not piece or piece.symbol() not in ('p', 'P') or piece.color != self.whose_turn:
                return False
            if piece.color == WHITE:
                return rank_idx == PROMOTION_RANK_WHITE
            else:
                return rank_idx == PROMOTION_RANK_BLACK

        def play_move_audio(self, move):
            if move.promotion:
                renpy.sound.play(AUDIO_PROMOTION)
            elif self.board.is_capture(move):
                renpy.sound.play(AUDIO_CAPTURE)
            else:
                renpy.sound.play(AUDIO_MOVE)

        def check_game_status(self):
            if self.board.is_checkmate():
                self.game_status = CHECKMATE
                renpy.sound.play(AUDIO_CHECKMATE)
                winner_str = jy_tr('Black') if self.whose_turn else jy_tr('White')
                renpy.notify(jy_tr('Checkmate! The winner is %s') % winner_str)
                self.winner = not self.whose_turn
                return

            if self.board.is_stalemate():
                self.game_status = STALEMATE
                renpy.sound.play(AUDIO_DRAW)
                renpy.notify(jy_tr('Stalemate'))
                return

            if self.board.can_claim_threefold_repetition():
                self.game_status = THREEFOLD
                self.show_claim_draw_ui(reason=jy_tr('Threefold repetition rule: '))
            elif self.board.can_claim_fifty_moves():
                self.game_status = FIFTYMOVES
                self.show_claim_draw_ui(reason=jy_tr('Fifty moves rule: '))

            if self.board.is_check():
                self.game_status = INCHECK
                renpy.sound.play(AUDIO_CHECK)
            else:
                self.game_status = None

        def show_claim_draw_ui(self, reason=''):
            renpy.show_screen('confirm',
                message=reason + jy_tr('Would you like to claim draw?'),
                yes_action=[
                    Hide('confirm'),
                    Play('sound', AUDIO_DRAW),
                    Return(DRAW)
                ],
                no_action=Hide('confirm'))
            renpy.restart_interaction()

        def add_highlight_move(self, move):
            src_file = chess.square_file(move.from_square)
            src_rank = chess.square_rank(move.from_square)
            dst_file = chess.square_file(move.to_square)
            dst_rank = chess.square_rank(move.to_square)
            self.highlighted_squares = [(src_file, src_rank), (dst_file, dst_rank)]

        def get_legal_dsts(self, src_file, src_rank):
            self.legal_dsts = []
            for move in self.board.legal_moves:
                if chess.square_file(move.from_square) == src_file and chess.square_rank(move.from_square) == src_rank:
                    self.legal_dsts.append((chess.square_file(move.to_square), chess.square_rank(move.to_square)))

        def make_move(self, move):
            self.play_move_audio(move)
            self.board.push(move)
            self.add_highlight_move(move)
            self.history.append(move)
            self.src_coord = None
            self.legal_dsts = []
            self.whose_turn = not self.whose_turn
            self.check_game_status()
            self.show_promotion_ui = False
            self.promotion = None
            renpy.redraw(self, 0)

        def undo_move(self):
            if self.ai_busy:
                renpy.notify(jy_tr('Please wait for Yuri to move'))
                return
            if self.uses_stockfish:
                if len(self.history) < 2:
                    renpy.notify(jy_tr('Nothing to undo yet'))
                    return
                self.board.pop()
                self.board.pop()
                self.history.pop()
                self.history.pop()
                self.whose_turn = self.player_color
            else:
                if not self.history:
                    renpy.notify(jy_tr('Nothing to undo yet'))
                    return
                self.board.pop()
                self.history.pop()
                self.whose_turn = not self.whose_turn

            renpy.sound.play(AUDIO_MOVE)
            self.src_coord = None
            self.legal_dsts = []
            if self.history:
                self.add_highlight_move(self.history[-1])
            else:
                self.highlighted_squares = []
            self.check_game_status()
            self.show_promotion_ui = False
            self.promotion = None
            renpy.redraw(self, 0)
            renpy.restart_interaction()

    def coord_to_square(coord, bottom_color=WHITE):
        x, y = coord
        if bottom_color == WHITE:
            file_idx = x // LOC_LEN
            rank_idx = INDEX_MAX - (y // LOC_LEN)
        else:
            file_idx = INDEX_MAX - (x // LOC_LEN)
            rank_idx = y // LOC_LEN
        file_idx = max(INDEX_MIN, min(INDEX_MAX, int(file_idx)))
        rank_idx = max(INDEX_MIN, min(INDEX_MAX, int(rank_idx)))
        return file_idx, rank_idx

    def indices_to_coord(file_idx, rank_idx, bottom_color=WHITE):
        if bottom_color == WHITE:
            x = LOC_LEN * file_idx
            y = LOC_LEN * (INDEX_MAX - rank_idx)
        else:
            x = LOC_LEN * (INDEX_MAX - file_idx)
            y = LOC_LEN * rank_idx
        return (x, y)

    def round_coord(x, y):
        x_clamped = max(0, min(CHESS_BOARD_SIDE_LEN - 1, int(x)))
        y_clamped = max(0, min(CHESS_BOARD_SIDE_LEN - 1, int(y)))
        x_round = (x_clamped // LOC_LEN) * LOC_LEN
        y_round = (y_clamped // LOC_LEN) * LOC_LEN
        return (x_round, y_round)

    def square_to_file_rank(square):
        square = square[:2]
        file_idx = ord(square[0]) - ord('a')
        rank_idx = int(square[1]) - 1
        return file_idx, rank_idx

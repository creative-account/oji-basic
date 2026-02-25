from lark import Lark, Tree
import sys
import os
import math
import random
import datetime

# ==========================================
# 1. 文法定義
# ==========================================
grammar = r"""
    ?start: program
    program: line+
    line: INT statement

    ?statement: rem_stmt | let_stmt | print_stmt | input_stmt 
              | if_stmt | goto_stmt | gosub_stmt | return_stmt 
              | dim_stmt | end_stmt

    rem_stmt: /【近況報告】.*/
    
    let_stmt: var _KW_LET expr
    print_stmt: _KW_PRINT expr
    input_stmt: _KW_INPUT var
    if_stmt: _KW_IF expr _KW_THEN statement
    goto_stmt: _KW_GOTO1 expr _KW_GOTO2
    gosub_stmt: _KW_GOSUB expr
    return_stmt: _KW_RETURN
    dim_stmt: _KW_DIM JNAME "(" expr ")"
    end_stmt: _KW_END

    ?expr: comp_expr
    ?comp_expr: arith_expr (COMP_OP arith_expr) -> bin_op
              | arith_expr
    ?arith_expr: arith_expr ADD_OP term -> bin_op
               | term
    ?term: term MUL_OP factor -> bin_op
         | factor
    ?factor: SIGN factor -> unary_op
           | power
    ?power: atom POW_OP factor -> bin_op
          | atom
    ?atom: NUMBER -> number
         | STRING -> string
         | "True" -> true_lit
         | "False" -> false_lit
         | var
         | "(" expr ")"

    var: JNAME ("(" [expr ("," expr)*] ")")?

    COMP_OP: "=" | "<>" | "<" | ">" | "<=" | ">="
    ADD_OP: "+" | "-"
    MUL_OP: "*" | "/" | "%"
    POW_OP: "^"
    SIGN: "+" | "-"

    _KW_LET.2: "は、オジサンのものダヨ❤️"
    _KW_PRINT.2: "語り合いたいナ🍶"
    _KW_INPUT.2: "教えてクレルカナ❓"
    _KW_IF.2: "もし"
    _KW_THEN.2: "なら、オジサン"
    _KW_GOTO1.2: "強引だけど、"
    _KW_GOTO2.2: "行に連れ去っちゃうゾ🚗💨"
    _KW_GOSUB.2: "ちょっと寄り道するネ🍻"
    _KW_RETURN.2: "無事に帰還したヨ🏠"
    _KW_DIM.2: "オジサンの記憶力🧠"
    _KW_END.2: "そろそろカミさんがうるさいから寝るネ💤"

    JNAME.0: /[a-zA-Z_ぁ-んァ-ヶー一-龥]+/
    
    %import common.NUMBER -> _NUM
    %import common.ESCAPED_STRING -> _STR
    %import common.WS
    %ignore WS
    
    NUMBER: _NUM
    STRING: _STR
    INT: /[0-9]+/
"""

# ==========================================
# 2. 評価器 (Evaluator)
# ==========================================
class OjiEvaluator:
    def __init__(self):
        self.parser = Lark(grammar, parser='lalr')
        self.env = {}         
        self.arrays = {}      
        self.lines = {}       
        self.call_stack = []  

    def eval_expr(self, tree):
        if not isinstance(tree, Tree):
            return tree.value

        rule = tree.data
        
        if rule == 'number':
            val_str = tree.children[0].value
            return float(val_str) if '.' in val_str else int(val_str)
        elif rule == 'string':
            return tree.children[0].value.strip('"')
        elif rule == 'true_lit':
            return True
        elif rule == 'false_lit':
            return False
        elif rule == 'var':
            name = tree.children[0].value
            args = []
            if len(tree.children) > 1:
                args = [self.eval_expr(child) for child in tree.children[1:]]
            
            # --- 既存のオジサン関数 ---
            if name == 'オジサンの気まぐれ': return random.random()
            elif name == 'オジサンのサイコロ': return random.randint(int(args[0]), int(args[1]))
            elif name == 'オジサンの定規': return len(args[0])
            elif name == 'キリよくするネ': return int(args[0])
            elif name == '言葉にするネ': return str(args[0])
            elif name == '切り捨てゴメン': return math.floor(args[0])
            elif name == 'ちょっと盛っちゃうゾ': return math.ceil(args[0])
            
            # --- 🌟今回追加した新関数🌟 ---
            elif name == 'ゼッタイ':  # abs(x)
                return abs(args[0])
            elif name == '左から':    # left(s, n)
                return str(args[0])[:int(args[1])]
            elif name == '右から':    # right(s, n)
                s = str(args[0])
                n = int(args[1])
                return s[-n:] if n > 0 else ""
            elif name == '真ん中から': # mid(s, p, l) ※BASICらしく1始まり(1-indexed)にしています
                s = str(args[0])
                p = int(args[1])
                l = int(args[2])
                return s[p-1 : p-1+l] if p > 0 else ""
            elif name == '今日の日付': # date()
                return datetime.datetime.now().strftime("%Y/%m/%d")
            elif name == '今の時間':   # time()
                return datetime.datetime.now().strftime("%H:%M:%S")
            elif name == '数字にするネ': # val(s) : 明示的なキャスト用
                try:
                    return float(args[0]) if '.' in str(args[0]) else int(args[0])
                except ValueError:
                    raise Exception(f"「{args[0]}」は数字に変換できないヨ💦")

            if not args:
                return self.env.get(name, 0) 
            else:
                idx = int(args[0])
                if name not in self.arrays:
                    raise Exception(f"配列「{name}」はまだ『オジサンの記憶力🧠』で準備されてないヨ💦")
                return self.arrays[name].get(idx, 0)
                
        elif rule == 'unary_op':
            sign = tree.children[0].value
            val = self.eval_expr(tree.children[1])
            try:
                return -val if sign == '-' else val
            except TypeError:
                raise Exception("文字にプラスマイナスはつけられないヨ💦")
                
        elif rule == 'bin_op':
            left = self.eval_expr(tree.children[0])
            op = tree.children[1].value
            right = self.eval_expr(tree.children[2])
            
            try:
                if op == '=': return left == right
                if op == '<>': return left != right
                
                if op in ['<', '>', '<=', '>=']:
                    if type(left) != type(right):
                        raise Exception("文字と数字は大きさの比較ができないヨ💦")
                    if op == '<': return left < right
                    if op == '>': return left > right
                    if op == '<=': return left <= right
                    if op == '>=': return left >= right
                
                if op == '+': return left + right
                if op == '-': return left - right
                if op == '*': return left * right
                if op == '/': return left / right
                if op == '%': return left % right
                if op == '^': return left ** right
                
            except TypeError:
                raise Exception(f"計算の型が合わないヨ💦（文字と数字を足そうとしたりしてないカナ？）")
            except ZeroDivisionError:
                raise Exception(f"0で割ろうとしちゃダメだヨ！オジサンの頭がパンクしちゃう🤯")

        raise Exception(f"計算できない式だヨ💦: {rule}")

    def execute_stmt(self, stmt_tree):
        rule = stmt_tree.data
        
        if rule == 'rem_stmt':
            pass
        elif rule == 'dim_stmt':
            name = stmt_tree.children[0].value
            self.arrays[name] = {}
        elif rule == 'let_stmt':
            var_node = stmt_tree.children[0]
            val = self.eval_expr(stmt_tree.children[1])
            name = var_node.children[0].value
            if len(var_node.children) == 1:
                self.env[name] = val
            else:
                idx = int(self.eval_expr(var_node.children[1]))
                if name not in self.arrays: self.arrays[name] = {}
                self.arrays[name][idx] = val
        elif rule == 'print_stmt':
            print(self.eval_expr(stmt_tree.children[0]))
        elif rule == 'input_stmt':
            var_node = stmt_tree.children[0]
            name = var_node.children[0].value
            
            try:
                user_input = input()
            except EOFError:
                user_input = ""
                
            # 💡【重要】暗黙の型変換を完全に廃止。入力はすべて「文字列」として格納する
            val = user_input 
            
            if len(var_node.children) == 1:
                self.env[name] = val
            else:
                idx = int(self.eval_expr(var_node.children[1]))
                if name not in self.arrays: self.arrays[name] = {}
                self.arrays[name][idx] = val
        elif rule == 'goto_stmt':
            return ('GOTO', int(self.eval_expr(stmt_tree.children[0])))
        elif rule == 'gosub_stmt':
            return ('GOSUB', int(self.eval_expr(stmt_tree.children[0])))
        elif rule == 'return_stmt':
            return 'RETURN'
        elif rule == 'end_stmt':
            return 'END'
        elif rule == 'if_stmt':
            cond = self.eval_expr(stmt_tree.children[0])
            if cond:
                return self.execute_stmt(stmt_tree.children[1])
                
        return None

    def run(self, source_code):
        tree = self.parser.parse(source_code)
        for line_node in tree.children:
            line_num = int(line_node.children[0].value)
            self.lines[line_num] = line_node.children[1]

        sorted_lines = sorted(self.lines.keys())
        if not sorted_lines: return
        
        pc_idx = 0
        while pc_idx < len(sorted_lines):
            line_num = sorted_lines[pc_idx]
            stmt = self.lines[line_num]
            
            # 💡修正: 実行をtry-exceptで囲んで、美しいエラー出力を実現
            try:
                signal = self.execute_stmt(stmt)
            except Exception as e:
                print(f"💦 痛恨のエラー！ {line_num}行目で問題が起きたヨ😅", file=sys.stderr)
                print(f"👉 原因: {e}", file=sys.stderr)
                break
            
            if signal == 'END':
                break
            elif signal == 'RETURN':
                if self.call_stack:
                    pc_idx = self.call_stack.pop()
                    continue
                else:
                    print(f"💦 痛恨のエラー！ {line_num}行目: 帰る場所がないヨ😅", file=sys.stderr)
                    break
            elif isinstance(signal, tuple):
                action, target = signal
                if target in self.lines:
                    if action == 'GOSUB':
                        self.call_stack.append(pc_idx + 1)
                    pc_idx = sorted_lines.index(target)
                    continue
                else:
                    print(f"💦 痛恨のエラー！ {line_num}行目: {target}行目が見つからないヨ😅", file=sys.stderr)
                    break
            
            pc_idx += 1

# （これ以下の if __name__ == "__main__": の部分は前回と同じです）

if __name__ == "__main__":
    if len(sys.argv) > 1:
        filename = sys.argv[1]
        
        if not os.path.exists(filename):
            print(f"💦 エラー！ 「{filename}」なんてファイル、どこにもないヨ😅", file=sys.stderr)
            sys.exit(1)
            
        with open(filename, "r", encoding="utf-8") as f:
            source = f.read()
            
        # 💡修正: 実行開始時のメッセージを削除
        evaluator = OjiEvaluator()
        evaluator.run(source)
    else:
        print("💡 使い方: python oji-basic.py <プログラム名.ob>")

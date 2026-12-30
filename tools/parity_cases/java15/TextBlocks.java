class TextBlocks {
    static final String C = """
        const \
        joined""";
    public static void main(String[] args) {
        String a = """
            Hello,
              "World" \""" quoted
            trailing\040\040
            tab\there   
            """;
        System.out.print(a.replace(' ', '.')); System.out.println(C + C.length());
        System.out.println("""
            one line""" + """

              blank first
            \s end
            """.length());
        System.out.println("""
	tab indent
	  more""".replace("\t", "T")); System.out.println(""" 
          \u0041\n\101 "" """ + args.length); System.out.println("""
            a
          b
         """);
        System.out.println(C == "const joined"); switch ("x\n") { case """
            x
            """: System.out.println("case"); }
    }
}

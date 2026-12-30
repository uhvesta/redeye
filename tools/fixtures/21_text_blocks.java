class Main {
    public static void main(String[] args) {
        String html = """
            <html>
                <body>
                    <p>Hello</p>
                </body>
            </html>
            """;
        System.out.println("html_len=" + html.length());
        System.out.print(html);

        String shifted = """
                line1
                  line2
            """;
        System.out.println("shifted_len=" + shifted.length());
        System.out.print(shifted);

        String cont = """
            alpha \
            beta\s
            "quoted"
            """;
        System.out.println("cont_len=" + cont.length());
        System.out.print(cont);
    }
}

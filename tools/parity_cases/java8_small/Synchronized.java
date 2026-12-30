class Synchronized {
    public static void main(String[] args) {
        Object o = new Object();
        synchronized (o) { System.out.println(Thread.holdsLock(o)); }
        System.out.println(Thread.holdsLock(o));
    }
}

import com.fasterxml.jackson.databind.ObjectMapper;
import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpServer;
import java.net.InetSocketAddress;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.sql.*;
import java.util.Map;

public class App {
    static final String DB="jdbc:sqlite:coffee-ratings.db";
    static final ObjectMapper JSON=new ObjectMapper();
    static Connection connect() throws Exception { return DriverManager.getConnection(DB); }
    static void send(HttpExchange x,int code,String body) throws Exception {
        byte[] bytes=body.getBytes(StandardCharsets.UTF_8);
        x.getResponseHeaders().set("Content-Type","application/json; charset=UTF-8");
        x.getResponseHeaders().set("Access-Control-Allow-Origin","*");
        x.getResponseHeaders().set("Access-Control-Allow-Methods","GET, POST, OPTIONS");
        x.getResponseHeaders().set("Access-Control-Allow-Headers","Content-Type");
        x.sendResponseHeaders(code,bytes.length);
        x.getResponseBody().write(bytes);
        x.close();
    }
    static Map<String,Object> stats() throws Exception {
        try(Connection c=connect(); Statement s=c.createStatement(); ResultSet r=s.executeQuery("SELECT total_votes,rating_sum FROM ratings WHERE id=1")){
            int votes=r.getInt(1),sum=r.getInt(2);
            return Map.of("votes",votes,"average",votes==0?0.0:Math.round(sum*10.0/votes)/10.0);
        }
    }
    static void ratings(HttpExchange x) throws Exception {
        if(x.getRequestMethod().equals("OPTIONS")){send(x,204,"");return;}
        if(x.getRequestMethod().equals("GET")){send(x,200,JSON.writeValueAsString(stats()));return;}
        if(!x.getRequestMethod().equals("POST")){send(x,405,"{\"error\":\"Method not allowed.\"}");return;}
        Map<?,?> data=JSON.readValue(x.getRequestBody(),Map.class);
        if(!(data.get("rating") instanceof Number)){send(x,400,"{\"error\":\"Choose a rating from 1 to 5.\"}");return;}
        int rating=((Number)data.get("rating")).intValue();
        if(rating<1||rating>5){send(x,400,"{\"error\":\"Rating must be from 1 to 5.\"}");return;}
        try(Connection c=connect();PreparedStatement p=c.prepareStatement("UPDATE ratings SET total_votes=total_votes+1,rating_sum=rating_sum+? WHERE id=1")){p.setInt(1,rating);p.executeUpdate();}
        send(x,200,JSON.writeValueAsString(stats()));
    }
    static void staticFiles(HttpExchange x) throws Exception {
        String path=x.getRequestURI().getPath();if(path.equals("/"))path="/index.html";
        Path base=Path.of("static").toAbsolutePath().normalize(),file=base.resolve(path.substring(1)).normalize();
        if(!file.startsWith(base)||!Files.exists(file)||Files.isDirectory(file)){byte[] b="Not found".getBytes();x.sendResponseHeaders(404,b.length);x.getResponseBody().write(b);x.close();return;}
        String type=file.toString().endsWith(".css")?"text/css":file.toString().endsWith(".js")?"application/javascript":"text/html";
        x.getResponseHeaders().set("Content-Type",type+"; charset=UTF-8");byte[] b=Files.readAllBytes(file);x.sendResponseHeaders(200,b.length);x.getResponseBody().write(b);x.close();
    }
    public static void main(String[] args) throws Exception {
        try(Connection c=connect();Statement s=c.createStatement()){s.executeUpdate("CREATE TABLE IF NOT EXISTS ratings(id INTEGER PRIMARY KEY CHECK(id=1),total_votes INTEGER NOT NULL DEFAULT 0,rating_sum INTEGER NOT NULL DEFAULT 0)");s.executeUpdate("INSERT OR IGNORE INTO ratings(id,total_votes,rating_sum) VALUES(1,0,0)");}
        HttpServer server=HttpServer.create(new InetSocketAddress(8080),0);
        server.createContext("/api/ratings",x->{try{ratings(x);}catch(Exception e){try{send(x,500,"{\"error\":\"Unable to process rating.\"}");}catch(Exception ignored){}}});
        server.createContext("/",x->{try{staticFiles(x);}catch(Exception e){try{send(x,500,"Server error");}catch(Exception ignored){}}});
        server.start();System.out.println("Coffee Rating App: http://localhost:8080");
    }
}

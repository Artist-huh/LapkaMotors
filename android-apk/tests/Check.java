package com.lapkamotors.garage;
import android.app.*;
import android.content.*;
import android.os.*;
import android.view.*;
import android.widget.*;
import java.util.*;
import java.io.*;
import java.net.*;
import org.json.*;
public class Check extends Instrumentation {
 MainActivity a; StringBuilder log=new StringBuilder(); volatile Throwable err; volatile boolean wait;
 static boolean offline,expired; static JSONObject car,record; static int writes;
 public void onCreate(Bundle b){super.onCreate(b);start();}
 static class Mock extends HttpURLConnection {
  ByteArrayOutputStream buf=new ByteArrayOutputStream();String response;
  Mock(URL u){super(u);}
  public void setRequestMethod(String m)throws ProtocolException{try{super.setRequestMethod(m);}catch(ProtocolException e){android.util.Log.i("LapkaQA","mock rejected "+m);method=m;}}
  public void connect(){}public void disconnect(){}public boolean usingProxy(){return false;}
  public OutputStream getOutputStream(){return buf;}
  public InputStream getInputStream()throws IOException{return new ByteArrayInputStream(response.getBytes("UTF-8"));}
  public int getResponseCode()throws IOException{
   if(offline)throw new IOException();
   try{
    String p=url.getPath();JSONObject data=buf.size()>0?new JSONObject(buf.toString("UTF-8")):new JSONObject();
    if(p.startsWith("/auth/")){
     if(p.endsWith("/token")&&!"password".equals(data.optString("password")))return 400;
     response=p.endsWith("/token")?"{\"access_token\":\"fake\",\"user\":{\"id\":\"test\"}}":"{}";return 200;
    }
    if(expired)return 401;
    boolean cars=p.endsWith("cars");JSONObject item=cars?car:record;
    if(method.equals("GET")){response=item==null?"[]":"["+item+"]";return 200;}
    if(method.equals("POST")){if(!data.optString("user_id").equals("test"))return 400;item=data.put("id",cars?1:2);}
    else if(method.equals("PATCH")){for(Iterator<String> it=data.keys();it.hasNext();){String k=it.next();item.put(k,data.get(k));}}
    else if(method.equals("DELETE"))item=null;else return 405;
    if(cars)car=item;else record=item;writes++;return 204;
   }catch(Exception e){throw new IOException(e);}
  }
 }
 void ui(Runnable r)throws Exception{runOnMainSync(()->{try{r.run();}catch(Throwable t){err=t;}});if(err!=null)throw new Exception(err);}
 void idle()throws Exception{for(int i=0;i<200;i++){ui(()->wait=a.busy);if(!wait){waitForIdleSync();return;}Thread.sleep(60);}throw new Exception("timed out");}
 void pass(String s){log.append("PASS "+s+"\n");android.util.Log.i("LapkaQA",s);}
 void expect(boolean b,String s)throws Exception{if(!b)throw new Exception("FAIL "+s+" page="+a.page);pass(s);}
 View find(View v,String text){
  if(v instanceof TextView && ((TextView)v).getText().toString().equals(text)&&v.isClickable())return v;
  if(v instanceof ViewGroup){ViewGroup g=(ViewGroup)v;for(int i=0;i<g.getChildCount();i++){View k=find(g.getChildAt(i),text);if(k!=null)return k;}}return null;
 }
 void click(String s)throws Exception{ui(()->{View v=find(a.root,s);if(v==null)throw new RuntimeException("No "+s);v.performClick();});idle();}
 void fill(String...args)throws Exception{ui(()->{int n=0;for(int i=0;i<a.body.getChildCount();i++){View v=a.body.getChildAt(i);if(v instanceof EditText&&n<args.length){if(args[n]!=null)((EditText)v).setText(args[n]);n++;}}if(n!=args.length)throw new RuntimeException("fields");});}
 void page(String s)throws Exception{expect(s.equals(a.page),s);}
 public void onStart(){
  Bundle b=new Bundle();int result=0;
  try{
   a=(MainActivity)startActivitySync(new Intent(getTargetContext(),MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
   page("login");
   try{HttpURLConnection conn=(HttpURLConnection)new URL(a.cfg.getString("url")).openConnection();conn.setRequestMethod("PATCH");pass("real PATCH accepted");conn.disconnect();}catch(Exception x){log.append("REAL PATCH "+x+"\n");}
   try{JSONObject settings=new JSONObject(a.api("/auth/v1/settings","GET",null));pass("Supabase HTTPS settings "+settings.has("disable_signup"));}catch(Exception x){log.append("LIVE ERROR "+x.getClass().getName()+"\n");}
   URL.setURLStreamHandlerFactory(protocol->!"mock".equals(protocol)?null:new URLStreamHandler(){protected URLConnection openConnection(URL u){return new Mock(u);}});
   a.cfg.put("url","mock://test");a.cfg.put("key","test");
   click("Войти");page("login");fill("test@example.invalid","");click("Забыли пароль?");page("login");click("Создать аккаунт");page("signup");
   fill("test@example.invalid","password");click("Зарегистрироваться");page("login");
   fill("test@example.invalid","wrong");click("Войти");page("login");
   offline=true;fill("test@example.invalid","password");click("Войти");page("login");offline=false;click("Войти");page("home");
   click("Добавить автомобиль");fill("Opel","Astra","1700","100");click("Сохранить");expect(writes==0,"reject bad year");
   fill("Opel","Astra","2005","100");click("Сохранить");page("garage");expect(car.getInt("year")==2005,"saved car");
   click("Изменить");fill("Opel","Corsa","2015","125");click("Сохранить");expect(car.getString("model").equals("Corsa"),"edited car");
   click("Главная");click("Обновить пробег");fill("12");click("Сохранить");expect(car.getInt("mileage")==125,"reject lower mileage");
   fill("325");click("Сохранить");expect(car.getInt("mileage")==325,"mileage saved");page("home");
   click("Записать обслуживание");fill("Замена шин",null,"125","30","200","note");click("Сохранить запись");page("log");
   expect(record.getInt("car_id")==1&&record.getInt("interval_days")==30,"record linked");
   click("Сроки");page("due");expect(text(a.body).contains("Пора обслужить"),"due at exact mileage");
   ui(()->{try{
    JSONObject test=new JSONObject(record.toString()).put("service_date","2001-01-01").put("interval_km",0);
    a.records=new JSONArray().put(test).put(test);a.show("due");
   }catch(Exception e){throw new RuntimeException(e);}});
   String content=text(a.body);expect(content.contains("Пора обслужить")&&content.indexOf("Замена шин")==content.lastIndexOf("Замена шин"),"past due date and dedup");
   click("Гараж");click("Добавить автомобиль");ui(()->a.onBackPressed());page("garage");
   click("Ещё");page("more");offline=true;click("Обновить данные");page("loading");offline=false;click("Повторить загрузку");page("home");
   ui(()->a.attempt(()->a.save("records",a.records.getJSONObject(0),null,"log")));idle();expect(record==null,"delete record");
   ui(()->a.attempt(()->a.save("cars",a.car,null,"garage")));idle();expect(car==null,"delete car");
   click("Ещё");click("Выйти из аккаунта");page("login");expect(a.token.isEmpty()&&a.cars.length()==0,"logout clears data");
   fill("test@example.invalid","password");expired=true;click("Войти");page("loading");click("Выйти");page("login");result=-1;
  }catch(Throwable t){log.append(android.util.Log.getStackTraceString(t));}
  b.putString("stream",log.toString());finish(result,b);
 }
 String text(View v){if(v instanceof TextView)return ((TextView)v).getText().toString();String r="";if(v instanceof ViewGroup){ViewGroup g=(ViewGroup)v;for(int i=0;i<g.getChildCount();i++)r+=text(g.getChildAt(i));}return r;}
}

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
 static final String DB1="eJzt209v0mAcB/CndKJbMmqiSa/PgcMIG4xChltiYgedg5X/bQZcmgJFwA0GLf/mRacXE0+evPk2NJq9AxM47UV4NvFoi0sWwMR4Mlm+n/Rp87TP83uePD39nqaFnNy0DFrv9E51i4bJfcIw5AmlhBDWLivkBvOH+t+wJDB4u879JKynRTxfuW/2BQAAAAAAAG61LOvm/X6mZOmVE8Psnthpp2Ya3b7Rri5WV2J5SVQkqoj7skQXHm609VNj0675LjzMXZ7nmdcvZjH7ptEzZyfXXP/ZLbqxRhc0azSRVqSnUp5m84mUmC/RI6lERVXJJNJ2hJSUVjaXejnRnBlQRSoqNJ2xiyrLVE0ncqq03PxMN81hp1fTGrrZmO+z3LjaM3TLqGl2Jj4fPS4diKqs0Jiaz9uz0pRESiooYio7F8Lnc7n5xzxDmu2aMbpeNr1vdWZ1bbYOWmh2cXL7e85bWbeLixMI98E+AQAAAAAAAMC1mstN/K/uhCfvpxeTy+nLyeXkM82JXqHiDQnesRRIRrPnYkUpDMpG9biYPcxFM+Io2KpEMtVus7irqMMjeWjn4KFRZlyOh8VxTNgWdrZCwpYg0O3wXiSyJwh1xk2CzigfnRGmbyafJl+m727G6cV3ypVd2RoFD4Jnj6KD1CAQ2g8cPks+N3OZYn0cOW8dJy19GO5Fw9FsJ9boVlqF5XFCa8TJ/68Id8V9/98rCwAAAAAAAAD/5AHrZxY2KFwP2eDq0naC8/2f4X4Q+wAAAAAAAACA22SVYXnm958SvwAn09x5",DB2="eJzt2k9P02AcB/DneQrWIVCNaXZYljwkEiCAYTPxZmLVqugYMLsEvCxleyQLWzfaguwqxj9H34AxvgViNDG8h8bgxQM3D571BfhsbOJgsOoFSL6f5OnWZ99f2+3Xy5P10Xyq6Av+pOKWbZ9fIxcJpeQm54SQiBy9ZJ8iR89f+5R0FyFX118P1Av73pHBrUG7f0W+AQAAAAA4wub9HjUaj9MXed9eKgmxURWOJ7zWa+/tjGlYJreMWymTt2b5aB/voFjg02nLvGdm+FxmesbILPKH5iI3stbsdFoeaMZMWxMdK9c84eZkuWUuWDw9K0c2leoczduNZOtE3cK+WK64tTAHbn65XEHWhMnb5cqa43P5+6S6JMvFkrCXxaFr5nfMu0Y2ZfGpznVO5eCV/KkYGTlUMbbpKWo0FqMvbzRa6Yp8xS14zZeetkY2J89MH+Vh14t5kfNr1VC9aeXD9vJ/O1R0fHkmuyRPVPNa1V2iK+Xjg//Y9Tl2Ljo+ThcbPfdWS3K1mfPE6ppw8gd3lbZ74MCHo45dFhNyb+zZA6pGdZ0+f9o4pmyUVx+srbo+c5K3z5JrO6GC5UpBlMIEa8J2j+9M97vkcHvqa3OmfSHaD7kBAAAAAAAAgDNCZyrR9ChjydmqKBme79rq19iCTpvTibbpAW2XKNoO0Xa0n9r3k752AAAAAAAAAAjrPFV02ngkQu6oEbHRryhx2no4il1gSow2n7Bhe///fybartwAAAAAAAAAwGkzxPqIRvUhRtmlJAveB2+TU8nrk4nkZHLq8qvHajBvcCojkb1IomNib/2/RbRvcgMAAAAAAAAAp8Uwi8h1//AQYwNy2f8m+BBsBx+DT8H2/uKe/opWr1AZizRiiaNTvwHokpqU";
 InputStream fixture(String s){return new java.util.zip.InflaterInputStream(new ByteArrayInputStream(android.util.Base64.decode(s,0)));}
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
   expect(text(a.body).contains("Имя пользователя"),"local username default");
   String unique="QA"+System.currentTimeMillis();
   click("Создать профиль");fill(unique,"123");click("Зарегистрироваться");page("signup");
   fill(unique,"1234");click("Зарегистрироваться");page("home");
   click("Добавить автомобиль");fill("Toyota","Camry","2017","5000");click("Сохранить");page("garage");
   click("Главная");click("Записать обслуживание");fill("Тест",null,"5000","30","500","комментарий");click("Сохранить запись");page("log");
   click("Главная");click("Обновить пробег");fill("5500");click("Сохранить");page("home");
   expect(text(a.body).contains("Пора обслужить"),"real local mileage");
   String owner=a.uid;
   click("Ещё");click("Выйти из аккаунта");fill(unique,"wrong");click("Войти");page("login");
   fill(unique,"1234");click("Войти");page("home");expect(a.records.length()==1&&a.cars.length()==1,"local persisted");
   click("Ещё");click("Выйти из аккаунта");click("Перенести профиль с ПК");page("transfer");ui(()->a.onBackPressed());
   try{a.local.transfer(fixture(DB1),fixture(DB2),"Профиль QA","incorrect");throw new Exception("bad password accepted");}catch(MainActivity.Problem ok){pass("reject wrong PC password");}
   String imported;
   try{imported=a.local.transfer(fixture(DB1),fixture(DB2),"Профиль QA","demo-1234");pass("PC SQLite import");}
   catch(MainActivity.Problem already){if(!already.getMessage().contains("занято"))throw already;imported=a.local.login("Профиль QA","demo-1234",false);}
   fill("Профиль QA","demo-1234");click("Войти");page("home");
   expect(a.uid.equals(imported)&&!owner.equals(imported)&&a.cars.length()==1&&a.records.length()==1&&a.car.getString("brand").equals("Opel"),"PC profile isolation");
   expect(a.local.read("expenses",imported).length()==1&&a.records.getJSONObject(0).getLong("car_id")==a.car.getLong("id"),"expense and journal links");
   expect(text(a.body).contains("Пора обслужить"),"matches Python due");
   try{a.local.save("cars",owner,a.car,null);throw new Exception("cross profile write");}catch(MainActivity.Problem ok){pass("reject cross-profile changes");}
   a.local.save("cars",owner,a.local.read("cars",owner).getJSONObject(0),null);
   expect(a.local.read("records",owner).length()==0&&a.local.read("records",imported).length()==1,"local cascade isolated");
   click("Ещё");click("Выйти из аккаунта");click("Вход через Supabase");
   try{HttpURLConnection conn=(HttpURLConnection)new URL(a.cfg.getString("url")).openConnection();conn.setRequestMethod("PATCH");pass("real PATCH accepted");conn.disconnect();}catch(Exception x){log.append("REAL PATCH "+x+"\n");}
   try{JSONObject settings=new JSONObject(a.api("/auth/v1/settings","GET",null));expect(settings.getJSONObject("external").getBoolean("email"),"Supabase email enabled");
   for(String path:new String[]{"cars?select=id,user_id,brand,model,year,mileage","records?select=id,user_id,car_id,service_type,service_date,mileage,interval_days,interval_km,note"})
    expect(new JSONArray(a.api("/rest/v1/"+path+"&limit=0","GET",null)).length()==0,"Supabase schema "+path.split("[?]")[0]);}catch(Exception x){log.append("LIVE ERROR "+x.getClass().getName()+"\n");}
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
